import { ArrowRight, ShieldCheck } from 'lucide-react'
import { useState } from 'react'
import type { FormEvent } from 'react'
import { api, messageOf, useData } from './lib'
import type { Actor } from './lib'
import { Brand } from './shell'
import { ErrorBox } from './ui'

export function Login({ receive, expired }: { receive: (actor: Actor) => void; expired: boolean }) {
  const config = useData<{demo_mode: boolean; roles: Record<string,string>}>('/auth/config')
  const [username,setUsername] = useState('admin')
  const [password,setPassword] = useState('')
  const [busy,setBusy] = useState(false)
  const [error,setError] = useState('')
  async function signIn(pass: string) {
    setBusy(true)
    setError('')
    try { receive(await api<Actor>('/auth/login','POST',{username,password:pass})) }
    catch (failure) { setError(messageOf(failure)) } finally { setBusy(false) }
  }
  function submit(event: FormEvent) { event.preventDefault(); void signIn(password) }

  const passwordFields = <div className="stack">
    <label>Password<input type="password" value={password} onChange={event => setPassword(event.target.value)}
      autoComplete="current-password" placeholder="Enter your password" required={!config.data?.demo_mode} /></label>
    <button className={`button ${config.data?.demo_mode ? 'secondary' : 'primary'}`} disabled={busy || !config.data || !password}>
      {busy ? 'Signing in…' : 'Sign in'}<ArrowRight size={17} />
    </button>
  </div>

  return <main className="login">
    <section className="login-panel">
      <div className="login-top"><Brand /></div>
      <div className="login-content">
        <h1>Research, relationships<br />and <em>approvals.</em></h1>
        <p>Find institutional investors, review the evidence, and rehearse outreach with human approval.</p>
        <ErrorBox message={error || config.error || (expired ? 'Your session has expired. Sign in to continue.' : '')} />
        <form className="stack" onSubmit={submit}>
          {config.data?.demo_mode
            ? <label>Workspace role<select value={username} onChange={event => setUsername(event.target.value)}>
                {Object.entries(config.data.roles).map(([value,label]) => <option key={value} value={value}>{label}</option>)}
              </select></label>
            : <label>Username<input autoComplete="username" value={username} onChange={event => setUsername(event.target.value)} required /></label>}
          {config.data?.demo_mode && <button type="button" className="button primary" disabled={busy} onClick={() => void signIn('axiom-demo')}>
            {busy ? 'Signing in…' : 'Enter demo workspace'}<ArrowRight size={17} /></button>}
          {config.data?.demo_mode ? <details className="password-login">
            <summary>Sign in with a password</summary>{passwordFields}
          </details> : passwordFields}
        </form>
        <div className="login-disclosure"><ShieldCheck size={17} /><span>Arcadia Credit Partners and its fund are fictional. Email and voice are restricted to practice.</span></div>
      </div>
      <div className="login-note">Independent assignment demo for IvyCap Ventures</div>
    </section>
    <section className="login-visual">
      <img src={new URL('./assets/entry.webp', import.meta.url).href} width="1152" height="1536" alt="Modern glass and stone office building seen through garden foliage" fetchPriority="high" />
    </section>
  </main>
}
