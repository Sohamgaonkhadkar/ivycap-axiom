import { ArrowRight, Check, ChevronRight, ExternalLink, Search, ShieldCheck, Sparkles, Telescope } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { api, can, dateLabel, fmt, initials, messageOf, pretty, query, useData } from './lib'
import type { AppProps, Claim, Fund, Investor, ParsedBrief, Run } from './lib'
import { Card, Download, Drawer, Empty, ErrorBox, Header, Pill, Status } from './ui'

const defaultBrief = (fund: Fund) => `Find Indian and global institutional investors that could commit at least INR ${fund.facts.minimum_crore} crore to a fund focused on ${fund.facts.type.toLowerCase()} in ${fund.facts.geography}. Include private credit managers, family offices, banks, insurers, pensions, development finance institutions, fund-of-funds, NBFCs and wealth distribution partners.`
const stages = ['Understand brief','Discover organisations','Retrieve and verify sources','Deduplicate and rank','Generate outreach','Complete']

export function Discovery({ fundId, fund, actor, notify, navigate }: AppProps) {
  const [customBrief, setBrief] = useState<string>()
  const brief = customBrief ?? (fund ? defaultBrief(fund) : '')
  const [exclusions, setExclusions] = useState('')
  const [target, setTarget] = useState(30)
  const [scope, setScope] = useState('')
  const [runId, setRunId] = useState(() => new URLSearchParams(window.location.search).get('run') ?? '')
  const [parsed, setParsed] = useState<ParsedBrief>()
  const [busy, setBusy] = useState('')
  const canRun = can(actor, 'research.run')
  const history = useData<Run[]>('/research/runs?' + query({ fund_id: fundId }), 4500)
  const active = history.data?.find(run => ['queued','running'].includes(run.status))
  const selected = runId || active?.id || history.data?.[0]?.id
  const run = useData<Run>(selected ? '/research/runs/' + selected : null, 2600)
  const stage = run.data?.stage.toLowerCase().startsWith('complete') ? 'Complete' : run.data?.stage
  const current = stages.indexOf(stage ?? '')
  const complete = run.data && ['completed','partial'].includes(run.data.status)

  function body() {
    return { fund_id: fundId, brief, exclusions: exclusions.split(/[,\n]/).map(v => v.trim()).filter(Boolean), target, scope: scope || null }
  }
  async function launch(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    setBusy('launch')
    try {
      const result = await api<{id: string}>('/research/runs', 'POST', body())
      setRunId(result.id); history.reload(); notify('Live research started')
    } catch (error) { notify(messageOf(error), true) } finally { setBusy('') }
  }
  async function interpret() {
    setBusy('interpret')
    try { setParsed(await api<ParsedBrief>('/research/interpret', 'POST', body())) }
    catch (error) { notify(messageOf(error), true) } finally { setBusy('') }
  }
  async function cancel() {
    if (!selected) return
    try { await api('/research/runs/' + selected + '/cancel', 'POST'); notify('Cancellation requested'); run.reload() }
    catch (error) { notify(messageOf(error), true) }
  }
  return <>
    <Header label="Investments" title="AI discovery" detail="Turn a sourcing brief into a shortlist supported by public records." />
    <ErrorBox message={history.error || run.error} />
    <div className="workflow-grid">
      <Card className="form-card"><div className="section-heading"><div><h2>Sourcing brief</h2><p>Describe the organisations and investment criteria you want to assess.</p></div>
        <span className="simple-icon"><Telescope size={20} /></span></div>
      {canRun ? <form onSubmit={launch} className="stack">
        <label>Investment brief<textarea value={brief} onChange={e => {setBrief(e.target.value); setParsed(undefined)}} rows={6} minLength={15} maxLength={3000} required /></label>
        <label>Exclude organisations <span className="muted">Optional</span><textarea value={exclusions} onChange={e => {setExclusions(e.target.value); setParsed(undefined)}} rows={2} placeholder="Names or website domains, separated by commas or new lines" /></label>
        <div className="form-grid"><label>Geographic scope<select value={scope} onChange={e => {setScope(e.target.value); setParsed(undefined)}}>
          <option value="">Interpret from brief</option><option value="India">India</option><option value="Global">Global</option><option value="Both">India and global</option></select></label>
          <label>Verification target<input type="number" min={1} max={60} value={target} onChange={e => {setTarget(Number(e.target.value)); setParsed(undefined)}} required /></label></div>
        {parsed && <div className="notice neutral"><div><strong>Interpreted requirements</strong><p>{parsed.interpretation_mode}</p>{parsed.mandate && <p>{parsed.mandate}</p>}{!!parsed.geographies?.length && <p>{parsed.geographies.join(', ')}</p>}<p>{parsed.scope} scope · INR {fmt(parsed.minimum_crore)} crore minimum</p>
          <div className="chips">{(parsed.categories.length ? parsed.categories : ['All categories']).map(category => <Pill key={category}>{category}</Pill>)}</div>
          {!!parsed.exclusions.length && <p>Excluded from this run: {parsed.exclusions.join(', ')}</p>}
        </div></div>}
        <div className="form-actions"><button className="button primary" disabled={!!busy || !!active || brief.trim().length < 15}><Sparkles size={17} />{busy === 'launch' ? 'Starting…' : 'Start live research'}</button>
          <button className="button secondary" type="button" disabled={!!busy || brief.trim().length < 15} onClick={() => void interpret()}>{busy === 'interpret' ? 'Interpreting…' : 'Preview brief'}</button></div>
      </form> : <Empty title="Research monitoring" detail="Administrators, analysts and fund managers can start research." />}
      </Card>
      <Card className="progress-card"><div className="section-heading"><div><h2>Research progress</h2><p>{run.data ? 'Started ' + dateLabel(run.data.created_at, true) : 'No research run selected'}</p></div>
        {run.data && <Status value={run.data.status} />}</div>
        {run.data ? <>
          <p aria-live="polite"><strong>{run.data.stage}</strong> · {run.data.events?.at(-1)?.detail}</p>
          <ol className="timeline">{stages.map((name,index) => <li key={name}
            className={index < current || complete ? 'done' : index === current ? 'working' : ''}>
            <span>{index < current || complete ? <Check size={13} /> : <span className="timeline-dot" />}</span><strong>{name}</strong>
          </li>)}</ol>
          <div className="progress-counts">{[['Candidates','candidates'],['Verified','verified'],['Diligence ranks','ranked']].map(([label, key]) =>
            <div key={key}><strong>{run.data?.counts[key as 'candidates'] ?? 0}</strong><small>{label}</small></div>)}</div>
          {run.data.counts.confirmed_eligible !== undefined && <p className="muted">
            {Object.entries(run.data.counts.diligence_ranks_by_role ?? {}).map(([role, count]) => `${role}: ${count} · `)}
            Confirmed eligible: {run.data.counts.confirmed_eligible}
          </p>}
          {run.data.events?.length ? <details className="details"><summary>Execution log</summary>
            <ul>{run.data.events.map((event,index) => <li key={index}>{event.detail}</li>)}</ul></details> : null}
          <div className="form-actions">
            {canRun && (run.data.user_id === actor.id || can(actor, 'research.cancel_any')) && ['queued','running'].includes(run.data.status) && <button className="button secondary" onClick={() => void cancel()}>Cancel run</button>}
            {canRun && run.data.can_resume && (run.data.user_id === actor.id || can(actor, 'research.cancel_any')) &&
              <button className="button secondary" disabled={!!active || !!busy} onClick={async () => {
                setBusy('resume')
                try { await api('/research/runs/' + selected + '/resume','POST'); run.reload(); history.reload() }
                catch (error) { notify(messageOf(error), true) } finally { setBusy('') }
              }}>Resume research</button>}
            {complete && !!run.data.counts.verified && <button className="button secondary" onClick={() => navigate('/investors?run=' + run.data?.id)}>View verified results <ArrowRight size={16} /></button>}
          </div>
        </> : <Empty title={run.loading ? 'Loading run' : 'Ready for research'} detail="Progress and source verification appear here after a run starts." loading={run.loading} />}
      </Card>
    </div>
    <Card className="spaced"><div className="section-heading padded"><div><h2>Research history</h2><p>Inspect the findings and execution log of previous runs.</p></div></div>
      <div className="table-wrap"><table><thead><tr><th>Sourcing brief</th><th>Started</th><th>Status</th><th>Verified</th><th></th></tr></thead>
        <tbody>{history.data?.map(item => <tr key={item.id}><td className="truncate-cell"><strong>{item.brief}</strong></td><td>{dateLabel(item.created_at, true)}</td>
          <td><Status value={item.status} /></td><td>{item.counts.verified ?? 0} / {item.target}</td>
          <td><button className="icon-button" aria-label={`Review research run ${item.id}`} onClick={() => setRunId(item.id)}><ChevronRight size={18} /></button></td></tr>)}</tbody></table></div>
      {!history.data?.length && <Empty title="No research runs yet" loading={history.loading} />}</Card>
  </>
}

export function EvidenceList({ claims }: { claims: Claim[] }) {
  return <div className="evidence-list">{claims.map(claim => <div className="evidence-item" key={claim.id}>
    <div className="inline-between"><div><span className="eyebrow">{claim.type}</span><h3>{claim.value}</h3></div><Pill tone={claim.status === 'verified' ? 'green' : 'amber'}>{claim.status === 'verified' ? 'Verified fact' : claim.status === 'supported' ? 'Evidence-supported assessment' : pretty(claim.status)}</Pill></div>
    <blockquote>{claim.excerpt}</blockquote><a href={claim.url} target="_blank" rel="noopener noreferrer">{claim.title || 'Open source'} <ExternalLink size={13} /></a>
    <small>{claim.reliability} · {claim.confidence} confidence · Retrieved {dateLabel(claim.retrieved_at)}{claim.published_at && ' · Published ' + dateLabel(claim.published_at)}</small>
  </div>)}</div>
}

function InvestorDetail({ investor, notify, actor, navigate, reload }: { investor: Investor; notify: AppProps['notify']; actor: AppProps['actor']; navigate: AppProps['navigate']; reload: () => void }) {
  const source = useData<Claim[]>(`/investors/${investor.id}/evidence?run_id=${investor.run_id}`)
  const [busy, setBusy] = useState(false)
  const [tab, setTab] = useState('Evidence')
  const canAct = can(actor, 'safety.opt_out')
  async function optOut() {
    if (!window.confirm(`Record a permanent opt-out for ${investor.name} across all funds?`)) return
    setBusy(true)
    try { await api('/safety/opted_out','POST',{ org_id: investor.id, reason: 'Manually recorded opt-out' }); notify('Permanent opt-out recorded'); reload() }
    catch (error) { notify(messageOf(error), true) } finally { setBusy(false) }
  }
  return <>
    <div className="chips"><Pill tone="green"><ShieldCheck size={13} />Identity verified</Pill><Pill>{investor.kind}</Pill>
      {investor.block && <Pill tone="red">{pretty(investor.block)}</Pill>}</div>
    <p className="muted">{investor.category} · {investor.region} · {investor.activity_status}</p>
    <div className="tabs">{(can(actor, 'outreach.read') ? ['Evidence','Ranking','Outreach'] : ['Evidence','Ranking']).map(value => <button key={value} className={value === tab ? 'active' : ''} onClick={() => setTab(value)}>{value}</button>)}</div>
    {tab === 'Evidence' && <><ErrorBox message={source.error} />{source.data?.length ? <EvidenceList claims={source.data} /> :
      <Empty title={source.loading ? 'Loading evidence' : 'No evidence for this run'} loading={source.loading} />}</>}
    {tab === 'Ranking' && <div className="stack detail-stack">
      <div className="inline-between"><h3>{investor.position ? `Rank #${investor.position}` : 'Directory prospect'}</h3><Pill tone="green">{investor.score} / 100</Pill></div>
      <p>{investor.explanation}</p><Pill tone="amber">{investor.eligibility}</Pill>
      {Object.entries(investor.breakdown).map(([key, points]) => <div className="score-bar" key={key}><span>{pretty(key)}</span>
        <div><i style={{width: `${points / (key === 'capacity' || key === 'experience' ? 25 : ['evidence','contact'].includes(key) ? 10 : 15) * 100}%`}} /></div><strong>{points}</strong></div>)}
      <h3>Unknown or needs review</h3><ul className="plain-list">{investor.missing.map(value => <li key={value}>{value}</li>)}</ul>
    </div>}
    {tab === 'Outreach' && <div className="stack detail-stack">
      <div className="chips"><Pill tone="green">{investor.strategy.channel}</Pill><Pill>{investor.strategy.role}</Pill></div>
      <p>{investor.strategy.rationale}</p><p>{investor.strategy.next}</p>
      <button className="button secondary" onClick={() => navigate('/outreach?run=' + investor.run_id)}>View practice drafts <ChevronRight size={16} /></button>
    </div>}
    {canAct && !investor.block && <div className="form-actions"><button className="button danger" disabled={busy} onClick={() => void optOut()}>Record permanent opt-out</button></div>}
  </>
}

export function Investors({ fundId, actor, notify, navigate, rankOnly = false }: AppProps & { rankOnly?: boolean }) {
  const [q, setQ] = useState(() => new URLSearchParams(window.location.search).get('q')?.slice(0,120) ?? '')
  const [category, setCategory] = useState('')
  const [runId, setRunId] = useState(() => new URLSearchParams(window.location.search).get('run') ?? '')
  const [current, setCurrent] = useState(() => new URLSearchParams(window.location.search).get('org') ?? '')
  const [sort, setSort] = useState('default')
  const [page, setPage] = useState(0)
  const history = useData<Run[]>('/research/runs?' + query({ fund_id: fundId }))
  const all = useData<{ run_id: string; items: Investor[]; categories: string[] }>('/investors?' + query({
    fund_id: fundId, run_id: runId, q, category, ranked: rankOnly,
  }))
  const displayed = [...(all.data?.items ?? [])]
  if (sort === 'name') displayed.sort((a,b) => a.name.localeCompare(b.name))
  if (sort === 'score') displayed.sort((a,b) => b.score - a.score || a.name.localeCompare(b.name))
  const pageSize = 15
  const pageCount = Math.max(1, Math.ceil(displayed.length / pageSize))
  const pageIndex = Math.min(page,pageCount - 1)
  const active = displayed.find(item => item.id === current)
  function closeDetail() {
    setCurrent('')
    const url = new URL(window.location.href)
    if (url.searchParams.has('org')) {
      url.searchParams.delete('org'); window.history.replaceState({}, '', url)
    }
  }
  return <>
    <Header label="Investments" title={rankOnly ? 'Investor ranking' : 'Investor directory'}
      detail={rankOnly ? 'Review the leading candidates, supporting evidence, and points requiring diligence.' :
        'Inspect sourced organisations, verification details, and outreach restrictions.'}
      actions={can(actor, 'research.export') && all.data?.run_id && <Download href={`/api/research/runs/${all.data.run_id}/export`}>Export evidence</Download>} />
    <ErrorBox message={all.error} />
    <div className="toolbar">
      <label className="searchbox"><Search size={17} /><input aria-label="Search investors" placeholder="Search organisation or category" value={q} maxLength={120} onChange={e => {setQ(e.target.value); setPage(0)}} /></label>
      <select aria-label="Investor category" value={category} onChange={e => {setCategory(e.target.value); setPage(0)}}><option value="">All categories</option>
        {all.data?.categories.map(item => <option key={item}>{item}</option>)}</select>
      <select aria-label="Research run" value={runId} onChange={e => {setRunId(e.target.value); setPage(0); closeDetail()}}><option value="">Latest completed run</option>
        {history.data?.filter(run => ['completed','partial'].includes(run.status)).map(run => <option key={run.id} value={run.id}>{dateLabel(run.created_at,true)} · {run.counts.verified ?? 0} verified</option>)}</select>
    <select aria-label="Sort investors" value={sort} onChange={e => {setSort(e.target.value); setPage(0)}}>
        <option value="default">{rankOnly ? 'Rank order' : 'Research order'}</option><option value="name">Organisation A–Z</option><option value="score">Fit score</option>
      </select>
    </div>
    <Card><div className="section-heading padded list-heading"><div><h2>{rankOnly ? 'Ranked shortlist' : 'Verified organisations'}</h2><p>{displayed.length} {displayed.length === 1 ? 'organisation' : 'organisations'}</p></div>
      {rankOnly && <Pill tone="amber">Eligibility requires human review</Pill>}</div>
      {displayed.length ? <div className="table-wrap"><table><thead><tr>{rankOnly && <th>Rank</th>}<th>Organisation</th><th>Category</th>
        <th>{rankOnly ? 'Fit score' : 'Evidence'}</th><th>Prospect type</th>{rankOnly && <th>Channel</th>}<th></th></tr></thead>
        <tbody>{displayed.slice(pageIndex * pageSize, (pageIndex + 1) * pageSize).map(item => <tr key={item.id}>
          {rankOnly && <td><span className="rank-chip">{item.position}</span></td>}<td><button className="table-name" onClick={() => setCurrent(item.id)}>
            <span className="avatar small">{initials(item.name)}</span><span><strong>{item.name}</strong><small>{item.region}</small></span></button></td>
          <td>{item.category}</td><td>{rankOnly ? <div className="index-score"><strong className="score">{item.score}<small> / 100</small></strong>
            <progress max={100} value={item.score} aria-label={`Fit score for ${item.name}`} /></div> :
            item.block ? <Pill tone="red">{pretty(item.block)}</Pill> : <Pill tone={item.activity_status === "Operating status unverified" ? "amber" : "green"}>{item.activity_status}</Pill>}</td>
          <td>{item.strategy.prospect_type ?? item.kind}</td>{rankOnly && <td>{item.strategy.channel}</td>}<td><button className="icon-button" aria-label={`Review ${item.name}`} onClick={() => setCurrent(item.id)}><ChevronRight size={18} /></button></td>
        </tr>)}</tbody></table></div> : <Empty title={all.loading ? 'Loading investor data' : 'No matching organisations'}
          detail={all.data?.run_id ? 'Change the category or search terms.' : 'Run live research to populate the directory.'} loading={all.loading}
          action={!all.data?.run_id && !all.loading && <button className="button secondary" onClick={() => navigate('/discovery')}>Open discovery</button>} />}
    {pageCount > 1 && <div className="pagination"><span>{pageIndex * pageSize + 1}–{Math.min(displayed.length,(pageIndex + 1) * pageSize)} of {displayed.length}</span>
      <div><button className="button secondary" disabled={pageIndex === 0} onClick={() => setPage(pageIndex - 1)}>Previous</button>
        <button className="button secondary" disabled={pageIndex + 1 >= pageCount} onClick={() => setPage(pageIndex + 1)}>Next</button></div></div>}
    </Card>
    {active && <Drawer title={active.name} close={closeDetail}><InvestorDetail investor={active} actor={actor} notify={notify} navigate={navigate} reload={() => {all.reload(); closeDetail()}} /></Drawer>}
  </>
}

type SearchResult = { id: string; name: string; category: string; score: number; reason: string;
  evidence: Pick<Claim, 'id' | 'type' | 'value' | 'url' | 'title' | 'excerpt' | 'status' | 'retrieved_at'>[] }
export function Assistant({ fundId, navigate }: AppProps) {
  const [input, setInput] = useState('')
  const [q, setQ] = useState('')
  const search = useData<{ finished_at: string | null; has_evidence: boolean; has_search_terms: boolean; results: SearchResult[]; mode: string; answers?: {claim_id:number; answer:string; quote:string; url:string; organisation:string}[] }>(q ? '/research/assistant?' + query({ fund_id: fundId, q }) : null)
  const suggestions = ['Which organisations mention private credit?', 'Which pension funds or insurers appear?', 'Which development finance institutions appear?', 'Which family offices or wealth managers appear?']
  function submit(value: string) {
    const term = value.trim()
    if (!term) return
    setInput(term)
    if (term === q) search.reload()
    else setQ(term)
  }
  return <>
    <Header label="Research & controls" title="Research assistant" detail="Search saved investor evidence and read the original sources."
      actions={<button className="button secondary" onClick={() => navigate('/discovery')}>Open live discovery <ArrowRight size={15} /></button>} />
    <Card className="form-card"><form className="assistant-form" onSubmit={e => { e.preventDefault(); submit(input) }}>
      <label className="searchbox"><Search size={18} /><input aria-label="Research question" value={input} onChange={e => setInput(e.target.value)} maxLength={160} placeholder="Search by investor or topic" required /></label>
      <button className="button primary" disabled={!input.trim() || search.loading}><Search size={16} />{search.loading ? 'Searching…' : 'Search evidence'}</button></form></Card>
    <ErrorBox message={search.error} />
    {!q && <Card className="research-start spaced">
      <div><h2>What would you like to research?</h2><p>Explore source excerpts from the active fund’s latest saved discovery run with evidence. Open live discovery to collect new evidence.</p></div>
      <div className="research-suggestions">{suggestions.map(value => <button key={value} onClick={() => submit(value)}>{value}<ArrowRight size={16}/></button>)}</div>
    </Card>}
    {q && (search.loading ? <Card className="spaced"><Empty title="Searching recorded evidence" loading /></Card>
      : search.error ? <Card className="spaced"><Empty title="Search could not be completed" detail="Retry the request or check the service connection." action={<button className="button secondary" onClick={search.reload}>Retry search</button>} /></Card>
      : search.data?.results.length ? <>
        <div className="section-heading research-results-heading"><div><h2>{search.data.results.length} matching organisations</h2><p>Saved evidence for “{q}” · discovery run completed {dateLabel(search.data.finished_at)}</p></div></div>
        <p>{search.data.mode}</p>
        {!!search.data.answers?.length && <Card className="form-card"><h2>Answer from saved evidence</h2>
          {search.data.answers.map((a,i) => <div key={i}><p>{a.answer}</p><blockquote>{a.quote}</blockquote>
            <a className="source-link" href={a.url} target="_blank" rel="noopener noreferrer">{a.organisation} · claim {a.claim_id}</a></div>)}</Card>}
        <div className="results-grid">{search.data.results.map(result => <Card key={result.id} className="form-card research-result">
          <div className="inline-between"><h2>{result.name}</h2><Pill>{result.score} / 100 fit</Pill></div>
          <p>{result.category} · {result.reason}</p><div className="stack compact">{result.evidence.slice(0,2).map(claim => <div className="evidence-item" key={claim.id}>
            <strong>{claim.type} · {claim.value}</strong><blockquote>{claim.excerpt}</blockquote>
            <a className="source-link" href={claim.url} target="_blank" rel="noopener noreferrer">{claim.title || 'Open source'} <ExternalLink size={13} /></a>
            <small>{claim.status === 'verified' ? 'Verified record' : 'Evidence-supported assessment'} · Retrieved {dateLabel(claim.retrieved_at)}</small>
          </div>)}</div>
        </Card>)}</div>
      </> : <Card className="spaced"><Empty
        title={!search.data?.has_evidence ? 'No saved evidence for this fund' : search.data.has_search_terms ? 'No matching evidence' : 'Enter a specific research question'}
        detail={search.data?.has_evidence ? 'Try a shorter query, an organisation name or an investor category.' : 'Complete a live discovery run before searching its evidence.'}
        action={<button className="button secondary" onClick={() => search.data?.has_evidence ? (setQ(''), setInput('')) : navigate('/discovery')}>{search.data?.has_evidence ? 'Try another search' : 'Open discovery'}</button>} /></Card>)}
  </>
}

export function Evaluation({ fundId }: AppProps) {
  const evaluation = useData<Run[]>('/system/evaluation?' + query({ fund_id: fundId }))
  const submission = useData<{ source_archive: boolean }>('/submission')
  const [current, setCurrent] = useState<Run>()
  return <>
    <Header label="Research & controls" title="Evaluation" detail="Review measured research outcomes and export evidence, rankings, and drafts." />
    <ErrorBox message={evaluation.error || submission.error} />
    <Card className="form-card">
      <h2>Assignment files</h2>
      <div className="form-actions"><Download href="/api/submission/architecture">Architecture note</Download>
        <Download href="/api/submission/evaluation">Test summary</Download><Download href="/api/submission/demo">Demo script</Download>
        {submission.data?.source_archive && <Download href="/api/submission/source">Source ZIP</Download>}</div>
    </Card>
    <div className="results-grid">{evaluation.data?.map(run => <Card key={run.id} className="form-card">
      <div className="inline-between"><h2>Research run</h2><Status value={run.status} /></div>
      <p className="muted">{dateLabel(run.created_at,true)} · {run.counts.elapsed_seconds ?? '—'} sec</p>
      <div className="progress-counts"><div><strong>{run.counts.candidates ?? 0}</strong><small>Candidates</small></div>
        <div><strong>{run.counts.verified ?? 0}</strong><small>Verified</small></div><div><strong>{run.counts.claims ?? 0}</strong><small>Evidence claims</small></div></div>
      <div className="form-actions"><button className="button secondary" onClick={() => setCurrent(run)}>Run details</button>
        <Download href={`/api/research/runs/${run.id}/export?format=json`}>JSON</Download><Download href={`/api/research/runs/${run.id}/export`}>CSV</Download></div>
    </Card>)}</div>
    {!evaluation.data?.length && <Card><Empty title={evaluation.loading ? 'Loading evaluation' : 'No completed research evaluation'} loading={evaluation.loading} /></Card>}
    {current && <Drawer title="Run evaluation" close={() => setCurrent(undefined)}>
      <div className="stack"><Status value={current.status} /><p>{current.brief}</p>
        <dl className="facts-list">{Object.entries(current.counts).filter(([, v]) => typeof v === 'number').map(([key,value]) =>
          <div key={key}><dt>{pretty(key)}</dt><dd>{value as number}</dd></div>)}</dl>
        <h3>Source checks requiring review</h3>
        {Object.keys(current.counts.source_failures ?? {}).length ?
          <ul className="plain-list">{Object.entries(current.counts.source_failures ?? {}).map(([key,value]) => <li key={key}>{key} · {value}</li>)}</ul> :
          <p className="muted">No source failures were recorded.</p>}
      </div>
    </Drawer>}
  </>
}
