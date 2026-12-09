import { ArrowDownToLine, ArrowRight, CircleAlert, FolderOpen, LoaderCircle, X } from 'lucide-react'
import { useEffect, useRef } from 'react'
import type { ReactNode } from 'react'
import { pretty } from './lib'

export function Header({ label, title, detail, actions }: { label?: string; title: string; detail?: string; actions?: ReactNode }) {
  return <div className="page-heading">
    <div>{label && <div className="eyebrow">{label}</div>}<h1>{title}</h1>{detail && <p>{detail}</p>}</div>
    {actions && <div className="heading-actions">{actions}</div>}
  </div>
}
export function Card({ children, className = '' }: { children: ReactNode; className?: string }) {
  return <section className={`card ${className}`}>{children}</section>
}
export function Pill({ children, tone }: { children: ReactNode; tone?: string }) {
  return <span className={`pill ${tone ?? ''}`}>{children}</span>
}
export function Status({ value }: { value: string }) {
  const good = ['completed', 'approved', 'executed', 'verified', 'active', 'done', 'conversation']
  const bad = ['opted_out', 'failed', 'rejected', 'do not contact', 'excluded', 'cancelled']
  const warm = ['pending', 'queued', 'running', 'revision_requested', 'scheduled', 'partial', 'awaiting_consent']
  const v = value.toLowerCase()
  const label = v === 'pending' ? 'Pending approval' : v === 'executed' ? 'Executed in practice' : pretty(value)
  return <Pill tone={good.includes(v) ? 'green' : bad.includes(v) ? 'red' : warm.includes(v) ? 'amber' : ''}>{label}</Pill>
}
export function ErrorBox({ message }: { message: string }) {
  return message ? <div className="notice error" role="alert"><CircleAlert size={17} />{message}</div> : null
}
export function Empty({ title, detail, action, loading }: { title: string; detail?: string; action?: ReactNode; loading?: boolean }) {
  return <div className="empty">{loading ? <LoaderCircle className="spin" size={27} /> : <FolderOpen size={25} />}
    <strong>{title}</strong>{detail && <p>{detail}</p>}{action}
  </div>
}
export function Download({ href, children }: { href: string; children: ReactNode }) {
  return <a className="button secondary" href={href}><ArrowDownToLine size={16} />{children}</a>
}
export function LinkButton({ children, onClick }: { children: ReactNode; onClick: () => void }) {
  return <button className="text-button" onClick={onClick}>{children}<ArrowRight size={15} /></button>
}
export function Drawer({ title, close, children }: { title: string; close: () => void; children: ReactNode }) {
  const root = useRef<HTMLDialogElement>(null)
  useEffect(() => {
    const dialog = root.current
    if (dialog && !dialog.open) dialog.showModal()
    return () => { if (dialog?.open) dialog.close() }
  }, [])
  return <dialog className="drawer" ref={root} aria-label={title} onCancel={event => { event.preventDefault(); close() }}
    onClick={event => { if (event.target === event.currentTarget) close() }}>
    <div className="drawer-inner">
      <header><h2>{title}</h2><button className="icon-button" onClick={close} aria-label="Close"><X size={21} /></button></header>
      <div className="drawer-content">{children}</div>
    </div>
  </dialog>
}
