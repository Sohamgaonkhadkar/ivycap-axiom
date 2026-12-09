import { Activity, ArrowDownToLine, ArrowRight, ArrowUpRight, BarChart3, CheckCircle2, ClipboardCheck, FlaskConical,
  Globe2, Layers3, MessageSquareText, Plus, Search, ShieldCheck, Timer, UsersRound } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { api, dateLabel, fmt, initials, messageOf, pretty, query, useData } from './lib'
import type { AppProps, Fund, FundFacts } from './lib'
import { Card, Empty, ErrorBox, Header, LinkButton, Pill, Status } from './ui'

type Analytics = { status: Record<string, number>; series: { period: string; value: number }[]; metric: string; provenance: string;
  start: string; end: string; totals: Record<string, number>; recent: { action: string; detail: string; created_at: string; provenance: string; name: string }[] }
const options = [1, 2, 3, 4, 6, 12]

function Chart({ data }: { data: Analytics }) {
  const [focus, setFocus] = useState<number | null>(null)
  const series = data.series
  const peak = Math.max(10, ...series.map(item => item.value))
  const tick = Math.max(1, Math.ceil(peak / 4))
  const y = (value: number) => 185 - value / (tick * 4) * 154
  const x = (index: number) => series.length > 1 ? 53 + index / (series.length - 1) * 568 : 337
  const coordinates = series.map((item, index) => `${x(index)},${y(item.value)}`)
  const selectedIndex = focus === null || !series[focus] ? series.length - 1 : focus
  const selected = series[selectedIndex]
  const labels = (period: string) => new Intl.DateTimeFormat('en-IN', { month: 'short', year: '2-digit', timeZone: 'UTC' })
    .format(new Date(period + '-01T00:00:00Z'))
  if (!selected) return <Empty title="No activity in this period" />
  const showEvery = Math.max(1, Math.ceil(series.length / 8))
  return <div className="chart">
    <div className="chart-value"><span className="chart-dot" /><strong>{fmt(selected.value)}</strong><span>{data.metric} · {labels(selected.period)}</span></div>
    <svg viewBox="0 0 649 224" role="img" aria-label={`${data.metric}, ${series.map(item => labels(item.period) + ': ' + item.value).join(', ')}`}>
      <defs><linearGradient id="chart-fill" x2="0" y2="1"><stop stopColor="#bdd6a8" stopOpacity=".61" /><stop offset="1" stopColor="#ecf2e5" stopOpacity=".2" /></linearGradient></defs>
      {[0, 1, 2, 3, 4].map(row => <g key={row}>
        <line x1="53" x2="621" y1={y(row * tick)} y2={y(row * tick)} className="chart-grid" />
        <text x="42" y={y(row * tick) + 4} textAnchor="end" className="chart-text">{row * tick}</text>
      </g>)}
      <polygon points={`${x(0)},185 ${coordinates.join(' ')} ${x(series.length - 1)},185`} fill="url(#chart-fill)" />
      <polyline points={coordinates.join(' ')} fill="none" stroke="#426c48" strokeWidth="3" strokeLinejoin="round" />
      {series.map((item, index) => <g key={item.period}>
        {index % showEvery === 0 && <text x={x(index)} y="211" textAnchor="middle" className="chart-text">{labels(item.period)}</text>}
        <circle cx={x(index)} cy={y(item.value)} r={index === selectedIndex ? 6 : 3.6} fill={index === selectedIndex ? '#426c48' : '#fff'} stroke="#426c48" strokeWidth="2" />
        <rect x={Math.max(45, x(index) - 16)} y="21" width="32" height="167" fill="transparent" onMouseEnter={() => setFocus(index)} />
      </g>)}
    </svg>
    {series.length > 1 && <label className="sr-only-label">Chart month <select value={selectedIndex} onChange={event => setFocus(Number(event.target.value))}>
      {series.map((entry, index) => <option value={index} key={entry.period}>{labels(entry.period)}</option>)}</select></label>}
  </div>
}

type TeamData = { staff: { id: string; name: string; department: string; role: string; work_status: string;
  open: number; completed: number; overdue: number; joined: string }[];
  tasks: { id: string; employee_id: string; title: string; priority: string; status: string; due_at: string; name: string }[];
  departments: string[] }

export function Dashboard({ fundId, fund, actor, navigate, analyticsOnly = false }: AppProps & { analyticsOnly?: boolean }) {
  const [months, setMonths] = useState(6)
  const [provenance, setProvenance] = useState('synthetic')
  const [useCustom, setUseCustom] = useState(false)
  const [start, setStart] = useState('')
  const [end, setEnd] = useState('')
  const [department, setDepartment] = useState('')
  const [employee, setEmployee] = useState('')
  const [channel, setChannel] = useState('')
  const [category, setCategory] = useState('')
  const team = useData<TeamData>(analyticsOnly && ['admin', 'hr', 'manager'].includes(actor.role) ? '/operations/team' : null)
  const analytics = useData<Analytics>('/analytics/overview?' + query({
    fund_id: fundId, months, provenance, start: useCustom ? start : '', end: useCustom ? end : '',
    department: provenance === 'synthetic' ? department : '', employee: provenance === 'synthetic' ? employee : '',
    category: provenance !== 'synthetic' ? category : '', channel: provenance === 'practice' ? channel : '',
  }))
  const data = analytics.data
  const hr = actor.role === 'hr'
  const metrics = [
    { label: 'Verified organisations', number: data?.status.verified, title: 'Live evidence', link: '/investors', icon: Globe2 },
    { label: 'Ranked prospects', number: data?.status.ranked, title: 'Reviewable shortlist', link: '/ranking', icon: Layers3 },
    { label: 'Pending approvals', number: data?.status.approvals, title: 'Practice actions', link: '/approvals', icon: ClipboardCheck },
    { label: 'Tracked relationships', number: data?.status.relationships, title: 'Fund workspace', link: '/relationships', icon: UsersRound },
  ]
  function downloadReport() {
    if (!data) return
    const report = [`# IvyCap Axiom operations report`, '', `Period: ${dateLabel(data.start)} to ${dateLabel(data.end)} IST`,
      `Provenance: ${data.provenance}`, '', ...Object.entries(data.totals).filter(([, v]) => typeof v === 'number')
        .map(([key, value]) => `- ${pretty(key)}: ${value}`), '', `## ${data.metric}`,
      ...data.series.map(point => `- ${point.period}: ${point.value}`)].join('\n')
    const url = URL.createObjectURL(new Blob([report], { type: 'text/markdown' }))
    const anchor = document.createElement('a')
    anchor.href = url
    anchor.download = 'axiom-operations-report.md'
    anchor.click()
    URL.revokeObjectURL(url)
  }
  return <>
    <Header label={analyticsOnly ? 'Operations' : 'Fund workspace'} title={analyticsOnly ? 'Historical analytics' : 'Executive overview'}
      detail={analyticsOnly ? 'Review operational activity across a selected period and data source.' :
        hr ? 'Track fictional team workload and investment operations activity.' : `Investment research and operations for ${fund?.facts.name ?? 'your selected fund'}.`}
      actions={analyticsOnly ? <button className="button secondary" disabled={!data} onClick={downloadReport}><ArrowDownToLine size={16} />Export report</button> :
        !hr && actor.role !== 'relations' && <button className="button primary" onClick={() => navigate('/discovery')}><Plus size={17} /> New research run</button>} />
    <ErrorBox message={analytics.error} />
    {!hr && !analyticsOnly && <div className="metrics-grid">{metrics.map(metric => <button className="metric-card" key={metric.label} onClick={() => navigate(metric.link)}>
      <div className="metric-top"><span className="metric-icon"><metric.icon size={19} strokeWidth={1.7} /></span><ArrowUpRight size={16} /></div>
      <div className="metric-number">{metric.number ?? '—'}</div><div className="metric-label">{metric.label}</div><div className="metric-sub">{metric.title}</div>
    </button>)}</div>}
    <div className={analyticsOnly || hr ? 'dashboard-grid full' : 'dashboard-grid'}>
      <Card className="chart-card"><div className="section-heading">
        <div><h2>Operations activity</h2><p>{analyticsOnly ? 'Monthly activity in the selected period' : 'Organisation reviews across the selected period'}</p></div>
        <select aria-label="Activity period" value={useCustom ? 'custom' : months} onChange={event => {
          setUseCustom(event.target.value === 'custom')
          if (event.target.value !== 'custom') setMonths(Number(event.target.value))
        }}>{options.map(n => <option value={n} key={n}>Last {n} {n === 1 ? 'month' : 'months'}</option>)}<option value="custom">Custom dates</option></select>
      </div>
      {(analyticsOnly || useCustom) && <div className="filter-grid">
        {analyticsOnly && !hr && <label>Data source<select value={provenance} onChange={e => setProvenance(e.target.value)}>
          <option value="synthetic">Synthetic operations</option><option value="live">Live research</option><option value="practice">Practice outreach</option></select></label>}
        {analyticsOnly && provenance === 'synthetic' && team.data && <>
          <label>Department<select value={department} onChange={e => {setDepartment(e.target.value); setEmployee('')}}><option value="">All departments</option>
            {team.data.departments.map(d => <option key={d}>{d}</option>)}</select></label>
          <label>Employee<select value={employee} onChange={e => setEmployee(e.target.value)}><option value="">All employees</option>
            {team.data.staff.filter(person => !department || person.department === department).map(person => <option key={person.id} value={person.id}>{person.name}</option>)}</select></label></>}
        {analyticsOnly && provenance !== 'synthetic' && <label>Investor category<input value={category} onChange={e => setCategory(e.target.value)} placeholder="All categories" /></label>}
        {analyticsOnly && provenance === 'practice' && <label>Channel<select value={channel} onChange={e => setChannel(e.target.value)}>
          <option value="">All channels</option><option value="email">Email</option><option value="voice">Voice</option></select></label>}
        {useCustom && <><label>Start date<input type="date" value={start} onChange={e => setStart(e.target.value)} /></label>
          <label>End date<input type="date" value={end} onChange={e => setEnd(e.target.value)} /></label></>}
      </div>}
      {data ? <Chart data={data} /> : <Empty title={analytics.loading ? 'Loading activity' : 'No activity'} loading={analytics.loading} />}
      <div className="section-foot"><Pill tone={provenance === 'synthetic' ? 'amber' : 'green'}>{provenance === 'synthetic' ? 'Synthetic operations data' : pretty(provenance) + ' data'}</Pill>
        {data && <span>{dateLabel(data.start)} – {dateLabel(data.end)} · IST</span>}</div>
      </Card>
      {!analyticsOnly && !hr && <Card className="activity-card"><div className="section-heading"><div>
        <h2>Recent activity</h2><p>Updates in this fund workspace</p></div><div className="simple-icon"><Activity size={18} /></div></div>
        {data?.recent.length ? <ul className="activity-list">{data.recent.map((entry, index) =>
          <li key={`${entry.created_at}-${entry.name}-${index}`}>
            <span className="activity-icon">{entry.provenance === 'live' ? <ShieldCheck size={16} /> : <MessageSquareText size={16} />}</span>
            <span><strong>{entry.name}</strong><small>{entry.action}</small></span>
            <time dateTime={entry.created_at}>{dateLabel(entry.created_at).replace(/ \d{4}$/, '')}</time>
          </li>)}</ul> : <Empty title="No activity recorded" detail="Start a research run to populate the workspace." />}
        <div className="section-foot"><LinkButton onClick={() => navigate('/relationships')}>View relationships</LinkButton></div>
      </Card>}
    </div>
    {analyticsOnly && data && <div className="metrics-grid short">{Object.entries(data.totals).filter(([, value]) => typeof value === 'number')
      .map(([key, number]) => <Card className="metric-card" key={key}><div className="metric-label">{pretty(key)}</div>
        <div className="metric-number">{fmt(number)}{key.endsWith('rate') ? '%' : ''}</div></Card>)}</div>}
    {!analyticsOnly && !hr && <section className="workspace-callout"><div className="callout-icon"><Search size={21} /></div>
      <div><h2>Research a new investor universe</h2><p>Use a sourcing brief and optional exclusions to build a shortlist from public evidence.</p></div>
      <button className="button light" onClick={() => navigate('/discovery')}>Open AI Discovery <ArrowRight size={16} /></button></section>}
  </>
}

const fundFields: { key: keyof FundFacts; label: string; numeric?: boolean; wide?: boolean }[] = [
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
  const allowed = ['admin','manager'].includes(actor.role)
  const change = (key: keyof FundFacts, value: string | number) => setDraft(old => old ? { ...old, [key]: value } : old)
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
        {allowed && <div className="form-actions"><button className="button primary" disabled={busy}><CheckCircle2 size={16} />{busy ? 'Saving…' : 'Save fund'}</button>
          {creating && <button className="button secondary" type="button" onClick={() => {setCreating(false); setDraft(fund?.facts)}}>Cancel</button>}</div>}
      </form>
    </Card> : <Empty title="Loading fund configuration" loading />}
  </>
}

export function Team({ notify }: AppProps) {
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
    <Header label="Operations" title="Team & workload" detail="Manage task assignments and review the workload of fictional team members." actions={<Pill tone="amber">Synthetic employee records</Pill>} />
    <ErrorBox message={team.error} />
    <div className="toolbar"><label className="searchbox"><Search size={17} /><input aria-label="Search team" placeholder="Search name or role" value={q} onChange={e => setQ(e.target.value)} /></label>
      <select aria-label="Department" value={department} onChange={e => {setDepartment(e.target.value); setSelected('')}}><option value="">All departments</option>
        {team.data?.departments.map(value => <option key={value}>{value}</option>)}</select></div>
    <div className="team-grid">{team.data?.staff.map(person => <button className={`metric-card employee ${selected === person.id ? 'selected' : ''}`} key={person.id}
      onClick={() => setSelected(old => old === person.id ? '' : person.id)}>
      <span className="avatar">{initials(person.name)}</span><strong>{person.name}</strong><small>{person.role} · {person.department}</small>
      <span className="employee-metrics"><span>{person.open} open</span><span>{person.completed} done</span><span>{person.overdue} overdue</span></span>
    </button>)}</div>
    {team.data?.staff.length === 0 && <Card><Empty title="No matching fictional employees" /></Card>}
    <Card className="form-card spaced"><div className="section-heading"><div><h2>Assign a task</h2><p>Track a practical assignment in the synthetic dataset.</p></div></div>
      <form onSubmit={add}><div className="filter-grid"><label>Employee<select required value={employee} onChange={e => setEmployee(e.target.value)}><option value="">Choose an employee</option>
        {team.data?.staff.map(p => <option key={p.id} value={p.id}>{p.name}</option>)}</select></label>
        <label>Task title<input required value={title} onChange={e => setTitle(e.target.value)} /></label>
        <label>Due date<input required type="date" value={due} onChange={e => setDue(e.target.value)} /></label>
        <label>Priority<select value={priority} onChange={e => setPriority(e.target.value)}>{['Normal','High','Urgent'].map(v => <option key={v}>{v}</option>)}</select></label></div>
        <div className="form-actions"><button className="button primary"><Plus size={16} />Assign task</button></div></form></Card>
    <Card className="spaced"><div className="section-heading padded"><div><h2>Work queue</h2><p>{selected ? `Showing tasks for ${team.data?.staff.find(p => p.id === selected)?.name}` : 'All visible team tasks'}</p></div></div>
      <div className="table-wrap"><table><thead><tr><th>Task</th><th>Assigned to</th><th>Due</th><th>Priority</th><th>Status</th></tr></thead>
        <tbody>{team.data?.tasks.filter(task => !selected || task.employee_id === selected).map(task => <tr key={task.id}>
          <td><strong>{task.title}</strong></td><td>{task.name}</td><td>{dateLabel(task.due_at)}</td><td><Pill tone={task.priority === 'Normal' ? '' : 'amber'}>{task.priority}</Pill></td>
          <td><select aria-label={`Status for ${task.title}`} value={task.status} onChange={e => void status(task.id,e.target.value)}>
            {['Open','In progress','Done'].map(v => <option key={v}>{v}</option>)}</select></td></tr>)}</tbody></table></div></Card>
  </>
}
