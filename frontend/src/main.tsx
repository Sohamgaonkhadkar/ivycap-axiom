import { Activity, ArrowRight, AudioLines, BarChart3, BookOpen, ChevronDown, ChevronRight, ClipboardCheck, Compass,
  Database, FlaskConical, Globe2, LayoutDashboard, LogOut, Mail, Menu, Network, ShieldCheck, UsersRound, X } from 'lucide-react'
import { useEffect, useState } from 'react'
import type { FormEvent } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/dm-sans'
import '@fontsource/instrument-serif/400.css'
import './styles.css'
import { api, initials, messageOf, useData } from './lib'
import type { Actor, AppProps, Fund } from './lib'
import { Dashboard, Funds, Team } from './dashboard'
import { Assistant, Discovery, Evaluation, Investors } from './research'
import { Controls, Outreach, Relationships, Voice } from './communications'
import { Empty, ErrorBox } from './ui'

const roles: Record<string,string> = { admin:'Administrator', analyst:'Investment analyst', manager:'Fund manager', relations:'Investor relations', hr:'HR manager' }
const nav = [
  { group: '', links: [{ path:'/dashboard', label:'Overview', icon:LayoutDashboard }] },
  { group: 'Investments', links: [
    { path:'/funds', label:'Fund management', icon:Database }, { path:'/discovery', label:'AI discovery', icon:Compass },
    { path:'/investors', label:'Investor directory', icon:Globe2 }, { path:'/ranking', label:'Investor ranking', icon:BarChart3 },
  ] },
  { group: 'Relationships', links: [
    { path:'/outreach', label:'Outreach studio', icon:Mail }, { path:'/approvals', label:'Approval centre', icon:ClipboardCheck },
    { path:'/voice', label:'AI voice practice', icon:AudioLines }, { path:'/relationships', label:'Relationship tracker', icon:Network },
  ] },
  { group: 'Operations', links: [{ path:'/analytics', label:'Historical analytics', icon:Activity }, { path:'/team', label:'Team & workload', icon:UsersRound }] },
  { group: 'Research & controls', links: [{ path:'/research', label:'Research assistant', icon:BookOpen },
    { path:'/evaluation', label:'Evaluation', icon:FlaskConical }, { path:'/audit', label:'Safety & audit', icon:ShieldCheck }] },
]

function logoText() { return <span className="brand-type">IvyCap<span> Axiom</span></span> }
function Brand() {
  return <div className="brand"><span className="logo-mark" aria-hidden="true"><i /><i /><i /></span>{logoText()}</div>
}
function Login({ receive }: { receive: (actor:Actor) => void }) {
  const config = useData<{demo_mode:boolean}>('/auth/config')
  const [username,setUsername] = useState('admin')
  const [password,setPassword] = useState('')
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  async function signIn(user: string, pass: string) {
    setBusy(true); setError('')
    try { receive(await api<Actor>('/auth/login','POST',{ username:user, password:pass })) }
    catch (failure) { setError(messageOf(failure)) } finally { setBusy(false) }
  }
  function submit(event:FormEvent) { event.preventDefault(); void signIn(username,password) }
  return <main className="login">
    <div className="login-hero"><Brand />
      <div className="login-statement"><span className="eyebrow">Investment & business operations</span>
        <h1>Research, diligence<br />and outreach.</h1>
        <p>Build source-backed investor shortlists and rehearse outreach with human approval.</p></div>
      <div className="login-note"><ShieldCheck size={16} />Independent assignment demo for IvyCap Ventures</div>
    </div>
    <section className="login-panel"><div className="login-content"><span className="eyebrow">IvyCap Axiom</span>
      <h2>Sign in</h2><p>Access the investment operations workspace.</p><ErrorBox message={error || config.error} />
      <form className="stack" onSubmit={submit}>
        {config.data?.demo_mode ? <label>Demo role<select value={username} onChange={event => setUsername(event.target.value)}>
          {Object.entries(roles).map(([value,label]) => <option key={value} value={value}>{label}</option>)}</select></label> :
          <label>Username<input autoComplete="username" value={username} onChange={event => setUsername(event.target.value)} required /></label>}
        <label>Password<input type="password" value={password} onChange={event => setPassword(event.target.value)} autoComplete="current-password"
          placeholder="Enter your password" required /></label>
        <button className="button primary" disabled={busy}>{busy ? 'Signing in…' : 'Sign in'}<ArrowRight size={17} /></button>
      </form>
      {config.data?.demo_mode && <button className="button secondary demo-button" disabled={busy} onClick={() => void signIn(username,'axiom-demo')}>
        Enter demo workspace <ArrowRight size={17} /></button>}
      <div className="login-disclosure"><ShieldCheck size={17} /><span>Arcadia Credit Partners and its fund are fictional. All outreach runs in practice mode.</span></div>
    </div></section>
  </main>
}

function routePath() { return window.location.pathname === '/' ? '/dashboard' : window.location.pathname.replace(/\/$/, '') }

function Workspace({ actor, leave }: {actor: Actor; leave: () => void}) {
  const [route,setRoute] = useState(routePath)
  const [routeVersion,setRouteVersion] = useState(0)
  const [fundId,setFundId] = useState(() => sessionStorage.getItem('axiom-current-fund') || 'arcadia')
  const [menu,setMenu] = useState(false)
  const [toast,setToast] = useState<{message:string;error:boolean;stamp:number}>()
  const funds = useData<Fund[]>(actor.role === 'hr' ? null : '/funds')
  const fund = funds.data?.find(item => item.id === fundId)
  const groups = nav.map(group => ({...group, links: group.links.filter(link => {
    if (actor.role === 'hr') return ['/dashboard','/team','/analytics'].includes(link.path)
    if (link.path === '/team') return ['admin','manager'].includes(actor.role)
    return true
  })})).filter(group => group.links.length)
  const links = groups.flatMap(group => group.links.map(link => ({...link, group:group.group})))
  const active = links.find(item => item.path === route) ?? links[0]
  useEffect(() => {
    const change = () => { setRoute(routePath()); setRouteVersion(v => v+1) }
    window.addEventListener('popstate',change)
    return () => window.removeEventListener('popstate',change)
  },[])
  useEffect(() => {
    if (!toast) return
    const time = window.setTimeout(() => setToast(undefined),5200)
    return () => window.clearTimeout(time)
  },[toast])
  function selectFund(id: string) { setFundId(id); sessionStorage.setItem('axiom-current-fund',id) }
  function navigate(path: string) {
    if (window.location.pathname + window.location.search !== path) history.pushState({},'',path)
    setRoute(routePath()); setRouteVersion(value => value+1); setMenu(false); window.scrollTo(0,0)
  }
  const props: AppProps = { fundId:actor.role === 'hr' ? 'arcadia' : fundId, fund, actor, navigate,
    notify: (message,error=false) => setToast({message,error,stamp:Date.now()}) }
  const key = active.path + fundId + routeVersion
  const pages: Record<string,React.ReactNode> = {
    '/dashboard':<Dashboard {...props} />,
    '/funds':<Funds {...props} key={fundId + (fund?.facts.name ?? '') + (fund?.facts.status ?? '')} onChange={id => { if (id) selectFund(id); funds.reload() }} />,
    '/discovery':<Discovery {...props} />,
    '/investors':<Investors {...props} />,
    '/ranking':<Investors {...props} rankOnly />,
    '/outreach':<Outreach {...props} />,
    '/approvals':<Outreach {...props} approvals />,
    '/voice':<Voice {...props} />,
    '/relationships':<Relationships {...props} />,
    '/analytics':<Dashboard {...props} analyticsOnly />,
    '/team':<Team {...props} />,
    '/research':<Assistant {...props} />,
    '/evaluation':<Evaluation {...props} />,
    '/audit':<Controls {...props} />,
  }
  async function logout() {
    try { await api('/auth/logout','POST'); leave() } catch (error) { props.notify(messageOf(error),true) }
  }
  return <div className="app-shell">
    {menu && <button className="mobile-backdrop" aria-label="Close navigation" onClick={() => setMenu(false)} />}
    <aside className={`sidebar ${menu ? 'open' : ''}`}>
      <a className="brand-link" href="/dashboard" onClick={event => {event.preventDefault(); navigate('/dashboard')}}><Brand /></a>
      <nav aria-label="Workspace navigation">{groups.map(group => <div className="nav-group" key={group.group}>
        {group.group && <p>{group.group}</p>}{group.links.map(link => <a href={link.path} key={link.path} className={link.path === active.path ? 'selected' : ''}
          aria-current={link.path === active.path ? 'page' : undefined} onClick={event => {event.preventDefault(); navigate(link.path)}}>
          <link.icon size={17} strokeWidth={1.75} /><span>{link.label}</span></a>)}</div>)}</nav>
      <div className="sidebar-footer"><span className="status-dot" /><span>Independent assignment demo</span></div>
    </aside>
    <div className="main-shell"><header className="topbar">
      <div className="breadcrumb"><button className="icon-button mobile-toggle" aria-label="Open navigation" onClick={() => setMenu(true)}><Menu size={22} /></button>
        <span>Workspace</span><ChevronRight size={14} /><strong>{active.label}</strong>
      </div>
      <div className="topbar-tools">
        {actor.role !== 'hr' && <label className="fund-picker"><Database size={16} /><select aria-label="Active fund" value={fundId} onChange={event => selectFund(event.target.value)}>
          {funds.data?.map(item => <option value={item.id} key={item.id}>{item.facts.name}</option>) ?? <option value={fundId}>Loading fund…</option>}</select></label>}
        <details className="account"><summary aria-label="Account menu"><span className="user-avatar">{initials(roles[actor.role] ?? actor.username)}</span>
          <span className="account-name">{roles[actor.role] ?? actor.username}</span><ChevronDown size={14} /></summary>
          <div><strong>{roles[actor.role]}</strong><small>Demo workspace</small><button className="button secondary" onClick={() => void logout()}><LogOut size={15} /> Sign out</button></div>
        </details>
      </div>
    </header>
    <main className="page" key={key}><ErrorBox message={funds.error} />{active.path === '/funds' && !fund && funds.loading ? <Empty title="Loading funds" loading /> : pages[active.path]}</main>
    <footer className="main-footer"><span>Independent assignment demo for IvyCap Ventures</span><span>Arcadia Credit Partners · fictional case study</span></footer>
    </div>
    {toast && <div role={toast.error ? 'alert' : 'status'} className={`toast ${toast.error ? 'error' : ''}`}>{toast.message}<button className="icon-button" aria-label="Dismiss message" onClick={() => setToast(undefined)}><X size={16} /></button></div>}
  </div>
}

function App() {
  const [actor,setActor] = useState<Actor | null>()
  useEffect(() => {
    let mounted = true
    void api<Actor>('/auth/me').then(value => { if(mounted) setActor(value) }).catch(() => {if(mounted) setActor(null)})
    return () => {mounted=false}
  },[])
  if (actor === undefined) return <main className="initial-state"><Brand /><Empty title="Loading workspace" loading /></main>
  if (!actor) return <Login receive={setActor} />
  return <Workspace actor={actor} leave={() => setActor(null)} />
}

const root = document.getElementById('root')
if (root) createRoot(root).render(<App />)
