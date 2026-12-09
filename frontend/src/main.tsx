import { X } from 'lucide-react'
import { useEffect, useState } from 'react'
import { createRoot } from 'react-dom/client'
import '@fontsource-variable/inter'
import '@fontsource-variable/newsreader/wght-italic.css'
import '@fontsource/ibm-plex-mono/400.css'
import './styles.css'
import { api, can, messageOf, useData } from './lib'
import type { Actor, AppProps, Fund } from './lib'
import { HistoricalAnalytics, Funds, Team } from './dashboard'
import { ExecutiveOverview } from './overview'
import { Assistant, Discovery, Evaluation, Investors } from './research'
import { Controls, Outreach, Relationships, Voice } from './communications'
import { Reports, Settings } from './operations'
import { Login } from './login'
import { Brand, Shell, workspaceNav } from './shell'
import { Card, Empty, ErrorBox } from './ui'

function routePath() {
  const route = window.location.pathname.replace(/\/$/, '')
  return ({'/overview':'/dashboard', '/rankings':'/ranking', '/assistant':'/research'} as Record<string, string>)[route] ?? (route || '/dashboard')
}

function Workspace({ actor, leave }: {actor:Actor; leave: () => void}) {
  const [route,setRoute] = useState(routePath)
  const [routeVersion,setRouteVersion] = useState(0)
  const fundKey = 'axiom-current-fund-' + actor.id
  const canSeeFunds = can(actor, 'fund.read')
  const [requestedFund,setRequestedFund] = useState(() => sessionStorage.getItem(fundKey) || 'arcadia')
  const [toast,setToast] = useState<{message:string;error:boolean;stamp:number}>()
  const funds = useData<Fund[]>(canSeeFunds ? '/funds' : null)
  const fund = funds.data?.find(item => item.id === requestedFund) ?? funds.data?.[0]
  const fundId = fund?.id ?? (canSeeFunds ? requestedFund : 'arcadia')
  const groups = workspaceNav(actor.pages)
  const links = groups.flatMap(group => group.links.map(link => ({...link, group:group.group})))
  const active = links.find(item => item.path === route) ?? links[0]
  useEffect(() => {
    const change = () => {setRoute(routePath()); setRouteVersion(v => v + 1)}
    window.addEventListener('popstate',change)
    return () => window.removeEventListener('popstate',change)
  },[])
  useEffect(() => {
    if (!toast) return
    const time = window.setTimeout(() => setToast(undefined),5200)
    return () => window.clearTimeout(time)
  },[toast])
  function selectFund(id: string) {
    if (id !== fundId && window.location.search) history.replaceState({}, '', window.location.pathname)
    setRequestedFund(id)
    sessionStorage.setItem(fundKey,id)
  }
  function navigate(path: string) {
    if (window.location.pathname + window.location.search !== path) history.pushState({},'',path)
    setRoute(routePath()); setRouteVersion(value => value+1); window.scrollTo(0,0)
  }
  const props: AppProps = {fundId, fund, actor, navigate, notify:(message,error=false) => setToast({message,error,stamp:Date.now()})}
  const key = route + fundId + routeVersion
  const pages: Record<string,React.ReactNode> = {
    '/dashboard':<ExecutiveOverview {...props} />,
    '/funds':<Funds {...props} key={fundId + (fund?.facts.name ?? '') + (fund?.facts.status ?? '')}
      onChange={id => { if (id) selectFund(id); funds.reload() }} />,
    '/discovery':<Discovery {...props} />,
    '/investors':<Investors {...props} />,
    '/ranking':<Investors {...props} rankOnly />,
    '/outreach':<Outreach {...props} />,
    '/approvals':<Outreach {...props} approvals />,
    '/voice':<Voice {...props} />,
    '/relationships':<Relationships {...props} />,
    '/analytics':<HistoricalAnalytics {...props} />,
    '/team':<Team {...props} />,
    '/reports':<Reports {...props} />,
    '/research':<Assistant {...props} />,
    '/evaluation':<Evaluation {...props} />,
    '/audit':<Controls {...props} />,
    '/settings':<Settings {...props} />,
  }
  async function logout() {
    try { await api('/auth/logout','POST'); leave() } catch (error) { props.notify(messageOf(error),true) }
  }
  return <>
    <Shell {...{actor, fundId, fund, active, groups, selectFund, navigate}} funds={funds.data} logout={() => void logout()}>
      <main id="workspace-main" className="page" key={key} tabIndex={-1}>
        <ErrorBox message={funds.error} />
        {!actor.pages.includes(route) ? <Card><Empty
          title={pages[route] ? 'Access restricted' : 'Workspace page not found'}
          detail={pages[route] ? 'Your current role cannot open this page.' : 'Choose a page from your workspace navigation.'}
          action={<button className="button secondary" onClick={() => navigate('/dashboard')}>Back to overview</button>} /></Card>
          : route === '/funds' && !fund && funds.loading ? <Empty title="Loading funds" loading /> : pages[route]}
      </main>
    </Shell>
    {toast && <div role={toast.error ? 'alert' : 'status'} className={`toast ${toast.error ? 'error' : ''}`}>{toast.message}
      <button className="icon-button" aria-label="Dismiss message" onClick={() => setToast(undefined)}><X size={16} /></button></div>}
  </>
}

function App() {
  const [actor,setActor] = useState<Actor | null>()
  const [expired, setExpired] = useState(false)
  useEffect(() => {
    let mounted = true
    const expire = () => {setExpired(true); setActor(null)}
    window.addEventListener('axiom-session-expired', expire)
    void api<Actor>('/auth/me').then(value => {if (mounted) setActor(value)}).catch(() => {if (mounted) setActor(null)})
    return () => {mounted = false; window.removeEventListener('axiom-session-expired', expire)}
  },[])
  if (actor === undefined) return <main className="initial-state"><Brand /><Empty title="Loading workspace" loading /></main>
  if (!actor) return <Login expired={expired} receive={value => {setExpired(false); setActor(value)}} />
  return <Workspace actor={actor} leave={() => setActor(null)} />
}

const root = document.getElementById('root')
if (root) createRoot(root).render(<App />)
