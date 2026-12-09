import { Activity, AudioLines, BarChart3, BookOpen, ChevronDown, ChevronRight, ClipboardCheck, Compass,
  FileText, FlaskConical, Globe2, Landmark, LayoutDashboard, LogOut, Mail, Menu, Network, PanelLeftClose, PanelLeftOpen,
  Search, Settings2, ShieldCheck, Trophy, UsersRound, X } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { MouseEvent, ReactNode } from 'react'
import { fmt, initials, query, useData } from './lib'
import type { Actor, Fund, Investor } from './lib'
import { ErrorBox } from './ui'

export const roles: Record<string,string> = { admin: 'Administrator', analyst: 'Investment analyst',
  manager: 'Fund manager', relations: 'Investor relations', hr: 'HR manager' }

const navigation = [
  { group: 'Workspace', links: [{ path: '/dashboard', label: 'Executive overview', icon: LayoutDashboard }] },
  { group: 'Investments', links: [
    { path: '/funds', label: 'Fund management', icon: Landmark }, { path: '/discovery', label: 'AI discovery', icon: Compass },
    { path: '/investors', label: 'Investor directory', icon: Globe2 }, { path: '/ranking', label: 'Investor ranking', icon: Trophy },
  ] },
  { group: 'Relationships', links: [
    { path: '/outreach', label: 'Outreach studio', icon: Mail }, { path: '/approvals', label: 'Approval centre', icon: ClipboardCheck },
    { path: '/voice', label: 'AI voice practice', icon: AudioLines }, { path: '/relationships', label: 'Relationship tracker', icon: Network },
  ] },
  { group: 'Operations', links: [
    { path: '/team', label: 'Team & workload', icon: UsersRound }, { path: '/analytics', label: 'Historical analytics', icon: BarChart3 },
    { path: '/reports', label: 'Reports', icon: FileText },
  ] },
  { group: 'Research & controls', links: [
    { path: '/research', label: 'Research assistant', icon: BookOpen }, { path: '/evaluation', label: 'Evaluation', icon: FlaskConical },
    { path: '/audit', label: 'Safety & audit', icon: ShieldCheck }, { path: '/settings', label: 'Settings', icon: Settings2 },
  ] },
]

export function workspaceNav(role: string) {
  return navigation.map(group => ({...group, links: group.links.filter(link => {
    if (role === 'hr') return ['/dashboard','/team','/analytics','/reports','/settings'].includes(link.path)
    if (link.path === '/team') return ['admin','manager'].includes(role)
    return true
  })})).filter(group => group.links.length)
}

export function Brand({ light = false }: { light?: boolean }) {
  const mark = light ? '#f3f1eb' : '#173c2e'
  return <span className={`brand ${light ? 'brand-light' : ''}`}>
    <svg width="32" height="32" viewBox="0 0 40 40" fill="none" aria-hidden="true">
      <path d="M20 4 35 34M20 4 5 34" stroke={mark} strokeWidth="3" strokeLinecap="round" />
      <path d="M12.5 23h15" stroke={light ? '#b7c8a8' : '#006734'} strokeWidth="3" strokeLinecap="round" />
      <circle cx="20" cy="4" r="3.2" fill={light ? '#b7c8a8' : '#006734'} />
      <circle cx="27.5" cy="23" r="2.4" fill={mark} />
    </svg>
    <span className="brand-type">IVYCAP <span>AXIOM</span></span>
  </span>
}

type Link = { path: string; label: string; icon: typeof Activity }
type Groups = ReturnType<typeof workspaceNav>

function CommandSearch({ groups, fundId, canSearchInvestors, close, navigate }: {
  groups: Groups; fundId: string; canSearchInvestors: boolean; close: () => void; navigate: (path: string) => void
}) {
  const dialog = useRef<HTMLDialogElement>(null)
  const [input,setInput] = useState('')
  const [term,setTerm] = useState('')
  const investors = useData<{items: Investor[]}>(canSearchInvestors && term.length > 1
    ? '/investors?' + query({fund_id:fundId, q:term}) : null)
  useEffect(() => {
    dialog.current?.showModal()
  }, [])
  useEffect(() => {
    const timer = window.setTimeout(() => setTerm(input.trim()), 160)
    return () => window.clearTimeout(timer)
  }, [input])
  const pages = groups.flatMap(group => group.links).filter(link => link.label.toLowerCase().includes(input.trim().toLowerCase()))
  const matches = term === input.trim() ? investors.data?.items.filter(investor =>
    investor.name.toLowerCase().includes(term.toLowerCase()) || investor.category.toLowerCase().includes(term.toLowerCase())).slice(0, 5) ?? [] : []
  function go(path: string) { close(); navigate(path) }
  return <dialog ref={dialog} className="command-dialog" aria-label="Search workspace"
    onCancel={event => { event.preventDefault(); close() }}
    onClick={event => { if (event.target === event.currentTarget) close() }}>
    <div className="command-content">
      <div className="command-input"><Search size={19} /><input value={input}
        autoFocus placeholder={canSearchInvestors ? 'Search pages and investors…' : 'Search pages…'} aria-label="Search pages and investors"
        onChange={event => setInput(event.target.value)}
        onKeyDown={event => {
          if (event.key === 'Enter' && (pages.length === 1 || (pages.length === 0 && matches.length === 1))) {
            event.preventDefault()
            go(pages[0]?.path ?? '/investors?' + query({ run: matches[0].run_id, org: matches[0].id, q: matches[0].name }))
          }
        }} /><button className="icon-button" aria-label="Close search" onClick={close}><X size={18} /></button></div>
      <div className="command-results">
        {pages.length > 0 && <h2>Pages</h2>}
        {pages.map(item => <button key={item.path} onClick={() => go(item.path)}><item.icon size={16} /><span>{item.label}</span><ChevronRight size={15} /></button>)}
        {canSearchInvestors && term.length > 1 && term === input.trim() && <>
          <h2>Verified investor directory</h2>
          <ErrorBox message={investors.error} />
          {matches.map(investor => <button key={investor.id} onClick={() =>
            go('/investors?' + query({run:investor.run_id,org:investor.id,q:investor.name}))}>
            <Globe2 size={16} /><span>{investor.name}<small>{investor.category}</small></span><ChevronRight size={15} /></button>)}
          {!matches.length && !investors.error && <p>{investors.loading ? 'Searching records…' : 'No matching organisations'}</p>}
        </>}
        {!pages.length && term.length < 2 && !matches.length && <p>No matching pages</p>}
      </div>
    </div>
  </dialog>
}

export function Shell({ actor, fundId, fund, funds, active, groups, selectFund, navigate, logout, children }: {
  actor: Actor; fundId: string; fund?: Fund; funds?: Fund[]; active: Link & {group:string}; groups: Groups
  selectFund: (id: string) => void; navigate: (path: string) => void; logout: () => void; children: ReactNode
}) {
  const [menu,setMenu] = useState(false)
  const [compact,setCompact] = useState(() => localStorage.getItem('axiom-nav-compact') === 'true')
  const [search,setSearch] = useState(false)
  const searchButton = useRef<HTMLButtonElement>(null)
  const menuButton = useRef<HTMLButtonElement>(null)
  const canSearchInvestors = actor.role !== 'hr'

  function closeSearch() {
    setSearch(false)
    requestAnimationFrame(() => searchButton.current?.focus())
  }
  function closeNav(restoreFocus = true) {
    setMenu(false)
    if (restoreFocus) requestAnimationFrame(() => menuButton.current?.focus())
  }
  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      if ((event.metaKey || event.ctrlKey) && event.key.toLowerCase() === 'k') {
        event.preventDefault()
        setSearch(open => !open)
      }
      if (event.key === 'Escape' && menu && !search) closeNav()
    }
    window.addEventListener('keydown',onKey)
    return () => window.removeEventListener('keydown',onKey)
  }, [menu, search])
  function follow(event: MouseEvent<HTMLAnchorElement>, path: string) {
    if (event.metaKey || event.ctrlKey || event.shiftKey || event.altKey || event.button !== 0) return
    event.preventDefault()
    closeNav(false)
    navigate(path)
  }
  return <div className={`app-shell ${compact ? 'compact-nav' : ''}`}>
    <a className="skip-link" href="#workspace-main">Skip to content</a>
    {menu && <button className="mobile-backdrop" aria-label="Close navigation" onClick={() => closeNav()} />}
    <aside className={`sidebar ${menu ? 'open' : ''}`}>
      <div className="sidebar-heading">
        <a className="brand-link" aria-label="IvyCap Axiom overview" href="/dashboard" onClick={event => follow(event,'/dashboard')}><Brand light /></a>
        <button className="icon-button mobile-close" aria-label="Close menu" onClick={() => closeNav()}><X size={20} /></button>
        {funds?.length ? <div className="fund-context">
          <label htmlFor="workspace-fund">Active fund</label>
          <div className="fund-picker"><select id="workspace-fund" value={fundId} onChange={event => selectFund(event.target.value)}>
            {funds.map(item => <option key={item.id} value={item.id}>{item.facts.name}</option>)}
          </select><ChevronDown size={14} aria-hidden="true" /></div>
          {fund && <p>₹{fmt(fund.facts.target_crore)} crore target</p>}
        </div> : null}
      </div>
      <nav aria-label="Workspace navigation">{groups.map(group => <div className="nav-group" key={group.group}>
        <p>{group.group}</p>{group.links.map(link => <a href={link.path} key={link.path} className={link.path === active.path ? 'selected' : ''}
          aria-current={link.path === active.path ? 'page' : undefined} aria-label={link.label} title={compact ? link.label : undefined}
          onClick={event => follow(event,link.path)}>
          <link.icon size={16} strokeWidth={1.8} /><span>{link.label}</span></a>)}</div>)}</nav>
      <div className="sidebar-footer"><span className="status-dot" /><span className="sidebar-mode">Practice workspace</span>
        <button className="icon-button compact-toggle" onClick={() => {
          setCompact(!compact); localStorage.setItem('axiom-nav-compact',String(!compact))
        }} aria-label={compact ? 'Expand navigation' : 'Collapse navigation'}>
          {compact ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}</button>
      </div>
    </aside>
    <div className="main-shell">
      <header className="topbar">
        <div className="breadcrumb"><button ref={menuButton} className="icon-button mobile-toggle" aria-label="Open navigation"
          aria-expanded={menu} onClick={() => setMenu(true)}><Menu size={22} /></button>
          <span>{active.group}</span><ChevronRight size={14} /><strong>{active.label}</strong>
        </div>
        <div className="topbar-tools">
          <button className="workspace-search" ref={searchButton} onClick={() => setSearch(true)} aria-label="Search workspace">
            <Search size={16} /><span>Search workspace</span><kbd>Ctrl K</kbd>
          </button>
          <details className="account"><summary aria-label="Account menu">
            <span className="user-avatar">{initials(roles[actor.role] ?? actor.username)}</span>
            <span className="account-name">{roles[actor.role] ?? actor.username}</span><ChevronDown size={14} />
          </summary><div><strong>{roles[actor.role] ?? actor.role}</strong><small>{actor.username}</small>
            <button className="button secondary" onClick={logout}><LogOut size={15} /> Sign out</button></div></details>
        </div>
      </header>
      {children}
      <footer className="main-footer"><span>Independent assignment demo for IvyCap Ventures</span><span>Arcadia Credit Partners · Fictional case study</span></footer>
    </div>
    {search && <CommandSearch groups={groups} fundId={fundId} canSearchInvestors={canSearchInvestors} close={closeSearch} navigate={navigate} />}
  </div>
}
