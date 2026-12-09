import { ArrowRight, ArrowUpRight, Plus } from 'lucide-react'
import { can, dateLabel, fmt, query, useData } from './lib'
import type { AppProps, Investor, Run } from './lib'
import { Card, Empty, ErrorBox, Header, LinkButton, Pill, Status } from './ui'

type WorkspaceActivity = {
  status: Record<string, number>;
  recent: { action:string; detail:string; created_at:string; name:string }[];
}

type Workload = { staff: {id:string; department:string; open:number; overdue:number}[] }

function calculateGroups(items: Investor[]) {
  const grouped = new Map<string,number>()
  for (const item of items) grouped.set(item.category,(grouped.get(item.category) ?? 0) + 1)
  return [...grouped].sort(([a,x],[b,y]) => y-x || a.localeCompare(b))
}
function calculateWorkload({staff}: Workload) {
  const groups = new Map<string,{people:number;open:number;overdue:number}>()
  for (const person of staff) {
    const group = groups.get(person.department) ?? {people:0,open:0,overdue:0}
    groups.set(person.department,{people:group.people+1,open:group.open+person.open,overdue:group.overdue+person.overdue})
  }
  return [...groups].sort(([a],[b]) => a.localeCompare(b))
}

export function ExecutiveOverview({ actor, fund, fundId, navigate }: AppProps) {
  const showResearch = can(actor, 'analytics.live')
  const showOutreach = can(actor, 'outreach.read')
  const teamOnly = !can(actor, 'fund.read')
  const canResearch = can(actor, 'research.run')
  const canSeeTeam = can(actor, 'team.read')
  const history = useData<Run[]>(showResearch ? '/research/runs?' + query({fund_id:fundId}) : null)
  const completed = history.data?.filter(run => ['completed','partial'].includes(run.status)) ?? []
  const latest = completed.find(run => !!run.counts.verified) ?? completed[0]
  const evidence = useData<{items:Investor[]}>(latest ? '/investors?' + query({fund_id:fundId,run_id:latest.id}) : null)
  const overview = useData<WorkspaceActivity>(teamOnly ? null : '/workspace/activity?' + query({fund_id:fundId}))
  const team = useData<Workload>(canSeeTeam ? '/operations/team' : null)
  const teamGroups = team.data ? calculateWorkload(team.data) : []
  const categoryGroups = calculateGroups(evidence.data?.items ?? [])
  const status = overview.data?.status
  const runList = history.data?.slice(0,5) ?? []
  const chartRuns = history.data?.filter(run => ['completed','partial'].includes(run.status)).slice(0,4).reverse() ?? []
  const chartPeak = Math.max(1,...chartRuns.flatMap(run => [run.counts.candidates ?? 0,run.counts.verified ?? 0]))
  const researchMetrics = [
    { label:'Candidates found',value:latest?.counts.candidates,path:'/discovery',sub:'Selected evidence run' },
    { label:'Verified organisations',value:latest?.counts.verified,path:'/investors',sub:'Organisation identities' },
    { label:'Ranked prospects',value:status?.ranked,path:'/ranking',sub:'Current shortlist' },
  ]
  const engagementMetrics = [
    { label:'Pending approvals',value:status?.approvals,path:'/approvals',sub:'Practice actions' },
    { label:'Tracked relationships',value:status?.relationships,path:'/relationships',sub:'Selected fund' },
  ]
  const metrics = teamOnly ? [
    { label:'Team members',value:team.data?.staff.length,path:'/team',sub:'Synthetic employee records' },
    { label:'Open tasks',value:team.data?.staff.reduce((sum,item) => sum+item.open,0),path:'/team',sub:'Across all departments' },
    { label:'Overdue tasks',value:team.data?.staff.reduce((sum,item) => sum+item.overdue,0),path:'/team',sub:'Open tasks past their due date' },
  ] : showResearch ? [...researchMetrics, ...(showOutreach ? engagementMetrics : [])] : [
    ...engagementMetrics,
    { label:'Executed practice actions',value:status?.outreach,path:'/outreach',sub:'Email and voice' },
    { label:'Scheduled follow-ups',value:status?.follow_ups,path:'/outreach',sub:'Sandbox email' },
  ]
  const due = team.data?.staff.reduce((sum, person) => sum + person.overdue, 0)
  const attention = [
    ...(showOutreach ? [{label:'Practice actions awaiting review',value:status?.approvals,path:'/approvals'}] : []),
    ...(showResearch ? [
      {label:'Operating status unverified',value:evidence.data?.items.filter(item => item.activity_status === 'Operating status unverified').length,path:'/investors'},
      {label:'Source checks requiring review',value:latest && Object.keys(latest.counts.source_failures ?? {}).length,path:'/evaluation'},
    ] : [{label:'Scheduled practice follow-ups',value:status?.follow_ups,path:'/outreach'}]),
    ...(canSeeTeam ? [{label:'Overdue team tasks',value:due,path:'/team'}] : []),
  ]
  const workload = canSeeTeam && <Card className="overview-mini"><div className="section-heading"><div>
    <h2>Department workload</h2><p>{can(actor, 'team.all') ? 'Synthetic team operations' : 'Fund management and investment research'}</p></div><LinkButton onClick={() => navigate('/team')}>Team</LinkButton></div>
    {teamGroups.length ? <ul className="workload-summary">{teamGroups.map(([name,counts]) =>
      <li key={name}><strong>{name}</strong><span>{counts.people} {counts.people === 1 ? 'person' : 'people'} · {counts.open} open{counts.overdue > 0 ? ` · ${counts.overdue} overdue` : ''}</span></li>)}</ul>
      : <Empty title={team.loading ? 'Loading workload' : 'No team records'} loading={team.loading} />}
  </Card>
  const navFromMetric = (path: string) => navigate(latest && (path === '/investors' || path === '/ranking')
    ? path + '?' + query({run:latest.id}) : path)
  return <>
    <Header label={teamOnly ? 'People operations' : showResearch ? 'Fund workspace' : 'Investor relations'} title="Executive overview" serifWord="overview"
      detail={teamOnly ? 'Review open tasks and workload across the fictional operations team.' :
        showResearch ? `Review ${showOutreach ? 'research, approvals and relationships' : 'verified evidence and ranking'} for ${fund?.facts.name ?? 'the active fund'}.` :
          `Track practice outreach, upcoming follow-ups and relationships for ${fund?.facts.name ?? 'the active fund'}.`}
      actions={<><button className="button secondary" onClick={() => navigate('/reports')}>Reports <ArrowUpRight size={15} /></button>
        {canResearch && <button className="button primary" onClick={() => navigate('/discovery')}><Plus size={16} />New research run</button>}</>} />
    <ErrorBox message={overview.error || history.error || evidence.error || team.error} />
    <Card className="overview-summary">
      <div className={`overview-metrics ${metrics.length === 3 ? 'three-metrics' : metrics.length === 4 ? 'four-metrics' : ''}`}>
        {metrics.map(metric => <button key={metric.label} onClick={() => navFromMetric(metric.path)}>
          <span className="overview-metric-label">{metric.label}<ArrowUpRight size={14} /></span>
          <strong>{metric.value !== undefined ? fmt(metric.value) : '—'}</strong><small>{metric.sub}</small>
        </button>)}
      </div>
      {!teamOnly && <div className="overview-insights">
        {showResearch ? <div className="overview-research">
          <div className="section-heading"><div><h2>Research activity</h2><p>Candidate and verification counts from recent completed runs</p></div>
            <div className="chart-key"><span>Found</span><span>Verified</span></div></div>
          {chartRuns.length ? <ul className="run-chart">
            {chartRuns.map(run => <li key={run.id}><time dateTime={run.created_at}>{dateLabel(run.created_at)}</time>
              <div className="run-chart-bars">
                <div><i style={{width:`${(run.counts.candidates ?? 0) / chartPeak * 100}%`}} /><b>{fmt(run.counts.candidates ?? 0)}</b></div>
                <div><i style={{width:`${(run.counts.verified ?? 0) / chartPeak * 100}%`}} /><b>{fmt(run.counts.verified ?? 0)}</b></div>
              </div></li>)}
          </ul> : <Empty title={history.loading ? 'Loading research' : 'No completed research runs'} loading={history.loading} />}
        </div> : <div className="overview-research"><div className="section-heading"><div>
          <h2>Recent practice activity</h2><p>Sandbox email and consented voice outcomes</p></div>
          <LinkButton onClick={() => navigate('/relationships')}>Tracker</LinkButton></div>
          {overview.data?.recent.length ? <ul className="workload-summary">{overview.data.recent.map((event,index) =>
            <li key={event.created_at + index}><strong>{event.name}</strong><span>{event.action} · {dateLabel(event.created_at)}</span></li>)}</ul>
            : <Empty title={overview.loading ? 'Loading activity' : 'No practice events recorded'} loading={overview.loading} />}
        </div>}
        <section className="overview-attention" aria-label="Requires attention">
          <div className="section-heading"><div><h2>Requires attention</h2><p>Open items for this workspace</p></div></div>
          <ul className="attention-list">{attention.map(item => <li key={item.label}><button onClick={() => navFromMetric(item.path)}>
            <span>{item.label}</span><strong>{item.value !== undefined ? fmt(item.value) : '—'}</strong><ArrowUpRight size={13} />
          </button></li>)}</ul>
        </section>
      </div>}
    </Card>
    <div className={`overview-details ${showResearch ? '' : 'full'}`}>
      <div className="overview-secondary">
      {showResearch && <Card>
        <div className="section-heading padded"><div><h2>Recent research runs</h2><p>Live sourcing history for the active fund</p></div>
          <LinkButton onClick={() => navigate('/discovery')}>All runs</LinkButton></div>
        {runList.length ? <div className="table-wrap"><table><thead><tr><th>Research brief</th><th>Status</th><th>Verified</th><th>Date</th><th><span className="sr-only">Open</span></th></tr></thead>
          <tbody>{runList.map(run => <tr key={run.id}><td className="overview-brief"><strong>{run.brief}</strong></td><td><Status value={run.status} /></td>
            <td>{run.counts.verified ?? '—'}</td><td>{dateLabel(run.created_at)}</td><td>
              <button className="icon-button" aria-label="Open research run" onClick={() => navigate('/discovery?' + query({run:run.id}))}><ArrowRight size={16} /></button>
            </td></tr>)}</tbody></table></div> : <Empty title={history.loading ? 'Loading research' : 'No research runs'} loading={history.loading} />}
      </Card>}
      {workload}
      </div>
      {showResearch && <div className="overview-secondary">
        <Card className="overview-mini"><div className="section-heading"><div><h2>Investor categories</h2><p>Verified identities in the latest run</p></div></div>
          {categoryGroups.length ? <ul className="category-bars">{categoryGroups.slice(0,5).map(([category,count]) => <li key={category}>
            <div><span>{category}</span><strong>{fmt(count)}</strong></div><progress value={count} max={categoryGroups[0][1]} aria-label={category} />
          </li>)}</ul> : <Empty title={evidence.loading ? 'Loading evidence' : 'No verified organisations'} loading={evidence.loading} />}</Card>
      </div>}
    </div>
    {showResearch && <div className="overview-note"><Pill tone="green">Live research</Pill><span>Verification describes the public evidence on record. Fund eligibility and commitment capacity require separate human review.</span></div>}
  </>
}
