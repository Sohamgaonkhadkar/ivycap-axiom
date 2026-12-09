import { ArrowDownToLine, CheckCircle2, Plus, Search } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { analyticsLabels, api, can, dateLabel, exportOperations, fmt, initials, messageOf, reportingLabel, reportingValue, query, useData } from './lib'
import type { Analytics, AnalyticsSource, AppProps, Fund, FundFacts } from './lib'
import { Card, Empty, ErrorBox, Header, Pill } from './ui'

const options = [1, 2, 3, 4, 6, 12]

function Chart({ data }: { data: Analytics }) {
  const [focus, setFocus] = useState<number | null>(null)
  const chart = useRef<HTMLDivElement>(null)
  const [width, setWidth] = useState(640)
  useEffect(() => {
    if (!chart.current) return
    const observer = new ResizeObserver(([entry]) => setWidth(Math.max(240, Math.round(entry.contentRect.width))))
    observer.observe(chart.current)
    return () => observer.disconnect()
  }, [])
  const series = data.series
  const peak = Math.max(1, ...series.map(item => item.value))
  const tick = Math.max(1, Math.ceil(peak / 4))
  const height = width < 540 ? 235 : 315
  const left = 52, right = width - 36, bottom = height - 36
  const y = (value: number) => bottom - value / (tick * 4) * (bottom - 21)
  const x = (index: number) => series.length > 1 ? left + index / (series.length - 1) * (right - left) : (left + right) / 2
  const coordinates = series.map((item, index) => `${x(index)},${y(item.value)}`)
  const selectedIndex = focus === null || !series[focus] ? series.length - 1 : focus
  const selected = series[selectedIndex]
  const labels = (period: string) => new Intl.DateTimeFormat('en-IN', { month: 'short', year: '2-digit', timeZone: 'UTC' })
    .format(new Date(period + '-01T00:00:00Z'))
  if (!data.available) return <Empty title="Data unavailable for this fund" detail="This data source has no records for the selected fund." />
  if (!selected || series.every(item => item.value === 0)) return <Empty title="No recorded activity in this period" detail="The selected filters returned zero activity. Try another period or filter." />
  const showEvery = Math.max(1, Math.ceil((series.length - 1) / Math.max(1, Math.floor((right - left) / 62))))
  const showLabel = (index: number) => index === series.length - 1 ||
    (index % showEvery === 0 && x(series.length - 1) - x(index) >= 55)
  return <div className="chart" ref={chart}>
    <div className="chart-toolbar"><div className="chart-value"><span className="chart-dot" /><strong>{fmt(selected.value)}</strong><span>{data.metric} · {labels(selected.period)}</span></div>
      {series.length > 1 && <label className="chart-month"><span className="sr-only">Chart month</span>
        <select aria-label="Chart month" value={selectedIndex} onChange={event => setFocus(Number(event.target.value))}>
          {series.map((entry, index) => <option value={index} key={entry.period}>{labels(entry.period)}</option>)}
        </select></label>}</div>
    <svg viewBox={`0 0 ${width} ${height}`} role="img" aria-label={`${data.metric}, ${series.map(item => labels(item.period) + ': ' + item.value).join(', ')}`}>
      <defs><linearGradient id="chart-fill" x2="0" y2="1"><stop stopColor="#bdd6a8" stopOpacity=".61" /><stop offset="1" stopColor="#ecf2e5" stopOpacity=".2" /></linearGradient></defs>
      {[0, 1, 2, 3, 4].map(row => <g key={row}>
        <line x1={left} x2={right} y1={y(row * tick)} y2={y(row * tick)} className="chart-grid" />
        <text x={left - 10} y={y(row * tick) + 4} textAnchor="end" className="chart-text">{fmt(row * tick)}</text>
      </g>)}
      <polygon points={`${x(0)},${bottom} ${coordinates.join(' ')} ${x(series.length - 1)},${bottom}`} fill="url(#chart-fill)" />
      <polyline points={coordinates.join(' ')} fill="none" stroke="#426c48" strokeWidth="3" strokeLinejoin="round" />
      {series.map((item, index) => <g key={item.period}>
        {showLabel(index) && <text x={x(index)} y={height - 11} textAnchor="middle" className="chart-text">{labels(item.period)}</text>}
        <circle cx={x(index)} cy={y(item.value)} r={index === selectedIndex ? 6 : 3.6} fill={index === selectedIndex ? '#426c48' : '#fff'} stroke="#426c48" strokeWidth="2" />
        <rect x={x(index) - 12} y="21" width="24" height={bottom - 14} fill="transparent" onPointerEnter={() => setFocus(index)} onClick={() => setFocus(index)} />
      </g>)}
    </svg>
  </div>
}

type TeamData = { staff: { id: string; name: string; department: string; role: string; work_status: string;
  open: number; completed: number; overdue: number; joined: string }[];
  tasks: { id: string; employee_id: string; title: string; priority: string; status: string; due_at: string; name: string }[];
  departments: string[] }

export function HistoricalAnalytics({ fundId, actor }: AppProps) {
  const [months, setMonths] = useState(6)
  const [provenance, setProvenance] = useState<AnalyticsSource>(actor.analytics_sources[0])
  const [useCustom, setUseCustom] = useState(false)
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [department, setDepartment] = useState('')
  const [employee, setEmployee] = useState('')
  const [channel, setChannel] = useState('')
  const [category, setCategory] = useState('')
  const team = useData<TeamData>(can(actor, 'team.read') && provenance === 'synthetic' ? '/operations/team' : null)
  const categories = useData<{categories:string[]}>(can(actor, 'investor.read') && provenance !== 'synthetic' ? '/investors?' + query({fund_id:fundId}) : null)
  const datesReady = !useCustom || (!!start && !!end && end >= start)
  const analytics = useData<Analytics>(datesReady ? '/analytics/overview?' + query({
    fund_id: fundId, months, provenance, start: useCustom ? start : '', end: useCustom ? end : '',
    department: provenance === 'synthetic' ? department : '', employee: provenance === 'synthetic' ? employee : '',
    category: provenance !== 'synthetic' ? category : '', channel: provenance === 'practice' ? channel : '',
  }) : null)
  const data = datesReady && !analytics.error ? analytics.data : undefined
  return <>
    <Header label="Operations" title="Historical analytics" detail="Review operational activity by period and data source."
      actions={<button className="button secondary" disabled={!data || analytics.loading}
        onClick={() => {if (data) exportOperations(data)}}><ArrowDownToLine size={16} />Export report</button>} />
    <ErrorBox message={datesReady ? analytics.error || team.error || categories.error : ''} />
    <Card className="chart-card">
      <div className="section-heading">
        <div><h2>{data?.metric ?? 'Operations activity'}</h2><p>Monthly activity in the selected period</p></div>
        <select aria-label="Activity period" value={useCustom ? 'custom' : months} onChange={event => {
          setUseCustom(event.target.value === 'custom')
          if (event.target.value !== 'custom') setMonths(Number(event.target.value))
        }}>{options.map(n => <option value={n} key={n}>Last {n} {n === 1 ? 'month' : 'months'}</option>)}
        <option value="custom">Custom dates</option></select>
      </div>
      <div className="filter-grid">
        {actor.analytics_sources.length > 1 && <label className="analytics-source">Data source<select aria-label="Data source" value={provenance} onChange={e => setProvenance(e.target.value as AnalyticsSource)}>
          {actor.analytics_sources.map(source => <option key={source} value={source}>{analyticsLabels[source]}</option>)}</select></label>}
        {provenance === 'synthetic' && team.data && <>
          <label>Department<select aria-label="Department" value={department} onChange={e => {setDepartment(e.target.value); setEmployee('')}}><option value="">All departments</option>
            {team.data.departments.map(d => <option key={d}>{d}</option>)}</select></label>
          <label>Employee<select aria-label="Employee" value={employee} onChange={e => setEmployee(e.target.value)}><option value="">All employees</option>
            {team.data.staff.filter(person => !department || person.department === department).map(person => <option key={person.id} value={person.id}>{person.name}</option>)}</select></label></>}
        {categories.data && provenance !== 'synthetic' && <label>Investor category<select aria-label="Investor category" value={category} onChange={e => setCategory(e.target.value)}><option value="">All categories</option>
          {categories.data?.categories.map(value => <option key={value}>{value}</option>)}</select></label>}
        {provenance === 'practice' && <label>Channel<select aria-label="Channel" value={channel} onChange={e => setChannel(e.target.value)}>
          <option value="">All channels</option><option value="email">Email</option><option value="voice">Voice</option></select></label>}
        {useCustom && <><label>Start date<input type="date" max={end || undefined} value={start} onChange={e => setStart(e.target.value)} /></label>
          <label>End date<input type="date" min={start || undefined} value={end} onChange={e => setEnd(e.target.value)} /></label></>}
      </div>
      {data && !analytics.loading && <div className="metrics-grid short">{Object.entries(data.totals)
        .map(([key, value]) => <Card className="metric-card" key={key}><div className="metric-label">{reportingLabel(key)}</div>
          <div className={value === null ? 'metric-unavailable' : 'metric-number'}>{reportingValue(key, value)}</div></Card>)}</div>}
      {!datesReady ? <Empty title="Choose a start date and an end date" detail="The end date must fall on or after the start date." /> :
        analytics.loading ? <Empty title="Loading activity" loading /> : data ? <Chart key={JSON.stringify(data.filters) + data.start + data.end + data.provenance} data={data} /> : <Empty title={analytics.error ? "Unable to load activity" : "Data unavailable"} action={analytics.error && <button className="button secondary" onClick={analytics.reload}>Retry</button>} />}
      <div className="section-foot"><Pill tone={provenance === 'synthetic' ? 'amber' : 'green'}>
        {provenance === 'synthetic' ? 'Synthetic operations data' : provenance === 'live' ? 'Live research data' : 'Practice outreach data'}</Pill>
        {data && <span>{dateLabel(data.start)} – {dateLabel(data.end)} · IST</span>}</div>
    </Card>
  </>
}

const fundFields: { key: Exclude<keyof FundFacts, 'score_weights'>; label: string; numeric?: boolean; wide?: boolean }[] = [
  {key:'name', label:'Fund name'}, {key:'manager', label:'Fund manager'}, {key:'type', label:'Fund type'}, {key:'location', label:'Location'},
  {key:'target_crore',label:'Target size, INR crore',numeric:true}, {key:'minimum_crore',label:'Minimum commitment, INR crore',numeric:true},
  {key:'geography',label:'Geographic focus'}, {key:'stages',label:'Startup stages'}, {key:'loan_crore',label:'Loan size, INR crore'},
  {key:'duration_months',label:'Loan duration, months'}, {key:'sectors',label:'Sectors',wide:true},
  {key:'objective',label:'Objective',wide:true}, {key:'placement',label:'Placement restriction',wide:true},
]

export function Funds({ fund, actor, notify, onChange }: AppProps & { onChange: (fund?: string) => void }) {
  const [draft, setDraft] = useState(fund?.facts)
  const [creating, setCreating] = useState(false)
  const [busy, setBusy] = useState(false)
  const allowed = can(actor, 'fund.edit')
  const change = (key: keyof FundFacts, value: string | number) => setDraft(old => old ? { ...old, [key]: value } : old)
  const weights = draft?.score_weights ?? {experience:25,capacity:25,geography:15,alignment:15,evidence:10,contact:10}
  async function save(event: FormEvent<HTMLFormElement>) {
    event.preventDefault()
    if (!draft || !allowed) return
    setBusy(true)
    try {
      const result = await api<Fund>(creating ? '/funds' : `/funds/${fund?.id}`, creating ? 'POST' : 'PATCH', draft)
      notify(creating ? 'Fund created' : 'Fund configuration saved')
      setCreating(false)
      onChange(result.id)
    } catch (error) { notify(messageOf(error), true) } finally { setBusy(false) }
  }
  return <>
    <Header label="Investments" title="Fund management" detail="Configure the approved facts used in research, outreach and practice calls."
      actions={allowed && <button className="button primary" onClick={() => { setCreating(true); setDraft(fund ? { ...fund.facts, name: '', status: 'Draft' } : undefined) }}><Plus size={17} /> New fund</button>} />
    {draft ? <Card className="form-card"><div className="section-heading"><div><h2>{creating ? 'Create a fund profile' : fund?.facts.name}</h2>
      <p>Arcadia is a fictional assignment fund. Each research run keeps a snapshot of its selected facts.</p></div>
      <Pill tone="amber">Fictional case study</Pill></div>
      <form onSubmit={save}>
        <div className="form-grid">{fundFields.map(field => <label key={field.key} className={field.wide ? 'wide' : ''}>{field.label}
          <input required disabled={!allowed} type={field.numeric ? 'number' : 'text'} min={field.numeric ? 0.01 : undefined} step={field.numeric ? 'any' : undefined}
            value={draft[field.key]} onChange={e => change(field.key, field.numeric ? e.target.valueAsNumber || 0 : e.target.value)} />
        </label>)}<label>Status<select disabled={!allowed} value={draft.status} onChange={e => change('status', e.target.value)}>
          {['Active','Draft','Archived'].map(value => <option key={value}>{value}</option>)}</select></label></div>
        <details className="details"><summary>Scoring weights</summary><p>Allocate 100 points across the six research criteria.</p>
          <div className="form-grid">{Object.entries(weights).map(([key,value]) => <label key={key}>{key}
            <input type="number" min={0} max={100} step={1} required disabled={!allowed} value={value}
              onChange={e => setDraft({...draft,score_weights:{...weights,[key]:e.target.valueAsNumber || 0}})} /></label>)}</div></details>
        {allowed && <div className="form-actions"><button className="button primary" disabled={busy}><CheckCircle2 size={16} />{busy ? 'Saving…' : 'Save fund'}</button>
          {creating && <button className="button secondary" type="button" onClick={() => {setCreating(false); setDraft(fund?.facts)}}>Cancel</button>}</div>}
      </form>
    </Card> : <Empty title="Loading fund configuration" loading />}
  </>
}

export function Team({ actor, notify }: AppProps) {
  const manage = can(actor, 'team.edit')
  const [q, setQ] = useState('')
  const [department, setDepartment] = useState('')
  const [employee, setEmployee] = useState('')
  const [title, setTitle] = useState('')
  const [due, setDue] = useState('')
  const [priority, setPriority] = useState('Normal')
  const [selected, setSelected] = useState('')
  const team = useData<TeamData>('/operations/team?' + query({ q, department }))
  async function add(event: FormEvent) {
    event.preventDefault()
    try {
      await api('/operations/tasks', 'POST', { employee_id: employee, title, due, priority })
      setTitle(''); setDue(''); notify('Fictional task assigned'); team.reload()
    } catch (error) { notify(messageOf(error), true) }
  }
  async function status(id: string, value: string) {
    try { await api(`/operations/tasks/${id}`, 'PATCH', { status: value }); team.reload() }
    catch (error) { notify(messageOf(error), true) }
  }
  return <>
    <Header label="Operations" title="Team & workload" detail={manage ? "Manage fictional task assignments and review workload." : "Review workload in the fund management and investment research teams."} actions={<Pill tone="amber">Synthetic employee records</Pill>} />
    <ErrorBox message={team.error} />
    <div className="toolbar"><label className="searchbox"><Search size={17} /><input aria-label="Search team" placeholder="Search name or role" value={q} onChange={e => setQ(e.target.value)} /></label>
      <select aria-label="Department" value={department} onChange={e => {setDepartment(e.target.value); setSelected('')}}><option value="">All departments</option>
        {team.data?.departments.map(value => <option key={value}>{value}</option>)}</select></div>
    <div className="team-grid">{team.data?.staff.map(person => <button className={`metric-card employee ${selected === person.id ? 'selected' : ''}`} key={person.id}
      onClick={() => setSelected(old => old === person.id ? '' : person.id)}>
      <span className="avatar">{initials(person.name)}</span><strong>{person.name}</strong><small>{person.role} · {person.department}</small>
      <span className="employee-metrics"><span>{person.open} open</span><span>{person.completed} done</span><span>{person.overdue} overdue</span></span>
    </button>)}</div>
    {!team.data?.staff.length && <Card><Empty title={team.loading ? "Loading employees" : team.error ? "Unable to load employees" : "No matching fictional employees"} loading={team.loading} action={team.error && <button className="button secondary" onClick={team.reload}>Retry</button>} /></Card>}
    {manage && <Card className="form-card spaced"><div className="section-heading"><div><h2>Assign a task</h2><p>Track a practical assignment in the synthetic dataset.</p></div></div>
      <form onSubmit={add}><div className="filter-grid"><label>Employee<select required value={employee} onChange={e => setEmployee(e.target.value)}><option value="">Choose an employee</option>
        {team.data?.staff.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
        <label>Task title<input required value={title} onChange={e => setTitle(e.target.value)} /></label>
        <label>Due date<input required type="date" value={due} onChange={e => setDue(e.target.value)} /></label>
        <label>Priority<select value={priority} onChange={e => setPriority(e.target.value)}>{['Normal','High','Urgent'].map(v => <option key={v}>{v}</option>)}</select></label></div>
        <div className="form-actions"><button className="button primary"><Plus size={16} />Assign task</button></div></form></Card>}
    <Card className="spaced"><div className="section-heading padded"><div><h2>Work queue</h2><p>{selected ? `Showing tasks for ${team.data?.staff.find(p => p.id === selected)?.name ?? "selected employee"}` : 'All visible team tasks'}</p></div></div>
      <div className="table-wrap"><table><thead><tr><th>Task</th><th>Assigned to</th><th>Due</th><th>Priority</th><th>Status</th></tr></thead>
        <tbody>{team.data?.tasks.filter(task => !selected || task.employee_id === selected).map(task => <tr key={task.id}>
          <td><strong>{task.title}</strong></td><td>{task.name}</td><td>{dateLabel(task.due_at)}</td><td><Pill tone={task.priority === 'Normal' ? '' : 'amber'}>{task.priority}</Pill></td>
          <td>{manage ? <select aria-label={`Status for ${task.title}`} value={task.status} onChange={e => void status(task.id,e.target.value)}>
            {['Open','In progress','Done'].map(v => <option key={v}>{v}</option>)}</select> : task.status}</td></tr>)}</tbody></table></div>{!team.data?.tasks.some(task => !selected || task.employee_id === selected) && <Empty title={team.loading ? "Loading tasks" : team.error ? "Unable to load tasks" : "No matching tasks"} loading={team.loading} />}</Card>
  </>
}
