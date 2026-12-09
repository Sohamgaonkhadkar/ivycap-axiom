import { ArrowDownToLine, FileText, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import { analyticsLabels, can, dateLabel, exportOperations, fmt, query, useData } from './lib'
import type { Analytics, AnalyticsSource, AppProps, Run } from './lib'
import { Card, Download, Empty, ErrorBox, Header, LinkButton, Pill, Status } from './ui'

export function Reports({ actor, fund, fundId, navigate }: AppProps) {
  const [months,setMonths] = useState(6)
  const [source,setSource] = useState<AnalyticsSource>(actor.analytics_sources[0])
  const [runId,setRunId] = useState('')
  const teamOnly = !can(actor, 'fund.read')
  const exportResearch = can(actor, 'research.export')
  const runs = useData<Run[]>(exportResearch ? '/research/runs?' + query({fund_id:fundId}) : null)
  const report = useData<Analytics>('/analytics/overview?' + query({fund_id:fundId, months, provenance:source}))
  const completed = runs.data?.filter(run => ['completed','partial'].includes(run.status)) ?? []
  const selected = completed.find(run => run.id === runId) ?? completed[0]
  return <>
    <Header label="Operations" title="Reports" detail={teamOnly ? 'Export a period summary of synthetic team operations.' :
      `Export the reports available to your role for ${fund?.facts.name ?? 'the active fund'}.`} />
    <ErrorBox message={report.error || runs.error} />
    <div className="workflow-grid">
      <Card className="form-card report-card"><div className="section-heading"><div><h2>Operations summary</h2>
        <p>{analyticsLabels[source]} · period totals and monthly activity</p></div><span className="simple-icon"><FileText size={19} /></span></div>
        <div className="form-grid">
          <label>Reporting period<select value={months} onChange={event => setMonths(Number(event.target.value))}>
            {[1,2,3,4,6,12].map(value => <option key={value} value={value}>Last {value} {value === 1 ? 'month' : 'months'}</option>)}
          </select></label>
          {actor.analytics_sources.length > 1 && <label>Data source<select aria-label="Data source" value={source} onChange={event => setSource(event.target.value as AnalyticsSource)}>
            {actor.analytics_sources.map(value => <option key={value} value={value}>{analyticsLabels[value]}</option>)}
          </select></label>}
        </div>
        {report.data && <p className="report-period">{dateLabel(report.data.start)} – {dateLabel(report.data.end)} · IST</p>}
        <div className="form-actions"><button className="button primary" disabled={!report.data || report.loading || !!report.error}
          onClick={() => {if (report.data) exportOperations(report.data)}}><ArrowDownToLine size={16} />Export summary</button>
          <LinkButton onClick={() => navigate('/analytics')}>Open analytics</LinkButton></div>
      </Card>
      {exportResearch && <Card className="form-card report-card"><div className="section-heading"><div><h2>Research evidence</h2>
        <p>{can(actor, 'outreach.read') ? 'Export citations, ranking rationale and practice drafts from a saved run.' : 'Export citations and ranking rationale from a saved run.'}</p></div><span className="simple-icon"><FileText size={19} /></span></div>
        {selected ? <div className="stack"><label>Research run<select value={selected.id} onChange={event => setRunId(event.target.value)}>
          {completed.map(run => <option key={run.id} value={run.id}>{dateLabel(run.created_at,true)} · {fmt(run.counts.verified ?? 0)} verified</option>)}
        </select></label><div className="inline-between"><span className="muted">{fmt(selected.counts.claims ?? 0)} evidence claims</span><Status value={selected.status} /></div>
        <div className="action-row"><Download href={`/api/research/runs/${selected.id}/export`}>Evidence CSV</Download>
          <Download href={`/api/research/runs/${selected.id}/export?format=json`}>Full run JSON</Download></div></div>
          : <Empty title={runs.loading ? 'Loading research runs' : 'No completed research runs'} loading={runs.loading}
            action={!runs.loading && <LinkButton onClick={() => navigate('/discovery')}>Open discovery</LinkButton>} />}
      </Card>}
    </div>
  </>
}

export function Settings({ actor, fund, navigate }: AppProps) {
  const auth = useData<{demo_mode:boolean}>('/auth/config')
  const voice = useData<{local_transcription:boolean}>(can(actor, 'voice.read') ? '/voice/capabilities' : null)
  return <>
    <Header label="Research & controls" title="Settings" detail="Review your workspace access and the controls enforced by the service." />
    <ErrorBox message={auth.error || voice.error} />
    <div className="workflow-grid">
      <Card className="form-card settings-card"><div className="section-heading"><div><h2>Account and workspace</h2><p>Current session and assigned access.</p></div></div>
        <dl className="facts-list"><div><dt>Username</dt><dd>{actor.username}</dd></div>
          <div><dt>Role</dt><dd>{actor.role_label}</dd></div>
          <div><dt>Authentication</dt><dd>{auth.data ? auth.data.demo_mode ? 'Demo sign-in' : 'Restricted sign-in' : 'Checking'}</dd></div>
          {fund && <div><dt>Active fund</dt><dd>{fund.facts.name}</dd></div>}
        </dl>
        {can(actor, 'fund.edit') && <div className="form-actions"><LinkButton onClick={() => navigate('/funds')}>Fund settings</LinkButton></div>}
      </Card>
      {can(actor, 'voice.read') && <Card className="form-card settings-card">
        <div className="section-heading"><div><h2>Practice controls</h2><p>These rules apply to outreach and voice sessions.</p></div><span className="simple-icon"><ShieldCheck size={19} /></span></div>
        <dl className="facts-list"><div><dt>Email delivery</dt><dd>Local sandbox inbox</dd></div>
          <div><dt>Outreach execution</dt><dd>Human approval required</dd></div>
          <div><dt>Voice and transcript</dt><dd>Participant consent required</dd></div>
          <div><dt>On-server speech transcription</dt><dd><Pill tone={voice.data?.local_transcription ? 'green' : undefined}>
            {voice.data ? voice.data.local_transcription ? 'Available' : 'On-device recognition or typed replies' : 'Checking'}</Pill></dd></div></dl>
        {can(actor, 'audit.read') && <div className="form-actions"><LinkButton onClick={() => navigate('/audit')}>Review safety controls</LinkButton></div>}
      </Card>}
    </div>
  </>
}
