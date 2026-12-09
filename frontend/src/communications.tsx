import { ArrowRight, Check, ChevronRight, ClipboardCheck, Inbox, Mail, MessageSquareText, Mic, MicOff, Play,
  Search, Shield, ShieldCheck, Square, Volume2 } from 'lucide-react'
import { useEffect, useRef, useState } from 'react'
import type { FormEvent } from 'react'
import { api, can, dateLabel, initials, messageOf, pretty, query, useData } from './lib'
import type { Action, AppProps, Claim, Investor, Session } from './lib'
import { EvidenceList } from './research'
import { browserVoice, onDeviceRecognition, recordingWav } from './speech'
import type { BrowserRecognition } from './speech'
import { Card, Download, Drawer, Empty, ErrorBox, Header, Pill, Status } from './ui'

type Delivery = { id: string; name: string; subject: string; body: string; destination: string; action: string; created_at: string }
type Block = { kind: string; value: string; reason: string; created_at: string }
type Relation = { org_id: string; name: string; category: string; kind: string; stage: string; interest: string; notes: string;
  owner: string; next_action: string; updated_at: string; last_interaction?: string; call_summary?: string;
  reported_capacity?: string; reported_timeline?: string; decision_role?: string; contact_route?: string;
  follow_up_due?: string; latest_action_status?: string }
type Event = { id: number; action: string; detail: string; provenance: string; created_at: string }
const stages = ['Verified','Draft ready','Approval pending','Approved','Test contacted','Replied','Meeting proposed','Meeting scheduled','Under review','Closed','Do Not Contact']
const editable = ['pending','approved','rejected','revision_requested','scheduled']
const actionLabel = (value: string) => ({initial:'Initial email', follow_up:'Follow-up email', voice:'Voice practice'} as Record<string,string>)[value] ?? pretty(value)

function ActionDetail({ action, props, refresh, review = false }: { action: Action; props: AppProps; refresh: () => void; review?: boolean }) {
  const [subject, setSubject] = useState(action.subject)
  const [body, setBody] = useState(action.body)
  const [note, setNote] = useState('')
  const [days, setDays] = useState(3)
  const [busy, setBusy] = useState('')
  const [tab, setTab] = useState('Message')
  const [failure, setFailure] = useState('')
  const evidence = useData<Claim[]>(tab === 'Evidence' ? `/investors/${action.org_id}/evidence?run_id=${action.run_id}` : null)
  const approve = review && can(props.actor, 'outreach.approve')
  const execute = !review && can(props.actor, 'outreach.execute')
  const edit = !review && can(props.actor, 'outreach.edit') && action.channel === 'email' && editable.includes(action.status) && !action.block
  const dirty = subject !== action.subject || body !== action.body
  const ready = ['approved','scheduled'].includes(action.status) && !action.block
  useEffect(() => { setSubject(action.subject); setBody(action.body) }, [action.subject, action.body])
  async function change(label: string, path: string, method: string, fields?: unknown) {
    setBusy(label); setFailure('')
    try { await api(path, method, fields); props.notify(label); refresh() }
    catch (error) { setFailure(messageOf(error)) } finally { setBusy('') }
  }
  return <div className="stack">
    <ErrorBox message={failure} />
    <div className="chips"><Status value={action.status} /><Pill>{actionLabel(action.action)}</Pill><Pill>Version {action.version}</Pill>
      {action.block && <Pill tone="red">{pretty(action.block)}</Pill>}</div>
    <div className="tabs">{['Message','Evidence'].map(value => <button className={value === tab ? 'active' : ''} key={value} onClick={() => setTab(value)}>{value}</button>)}</div>
    {tab === 'Evidence' ? <><ErrorBox message={evidence.error} />{evidence.data ? <EvidenceList claims={evidence.data} /> : <Empty title="Loading evidence" loading />}</> : <>
      <label>Subject<input value={subject} onChange={e => setSubject(e.target.value)} readOnly={!edit} maxLength={260} /></label>
      <label>Practice message<textarea value={body} onChange={e => setBody(e.target.value)} readOnly={!edit} rows={10} maxLength={3500} /></label>
      {review && action.strategy && <div className="notice neutral"><div><strong>{action.strategy.channel} · {action.strategy.role}</strong><p>{action.strategy.rationale}</p></div></div>}
      <dl className="facts-list"><div><dt>Practice destination</dt><dd>{action.approved_destination ??
        (action.channel === 'email' ? 'reviewer@axiom.test · local inbox' : 'Consenting browser participant')}</dd></div>
        {action.approved_at && <div><dt>Approved by</dt><dd>{action.approved_by} · {dateLabel(action.approved_at,true)}</dd></div>}
        {action.due_at && <div><dt>Follow-up due</dt><dd>{dateLabel(action.due_at,true)}</dd></div>}
        {action.decision_note && <div><dt>Review note</dt><dd>{action.decision_note}</dd></div>}</dl>
      {dirty && <div className="notice neutral"><Shield size={17} />Saving changes resets any existing approval.</div>}
      {edit && dirty && <button className="button secondary" disabled={!!busy} onClick={() => void change('Draft saved', `/outreach/actions/${action.id}`, 'PATCH', {subject,body})}>Save draft changes</button>}
      {approve && !dirty && !action.block && ['pending','revision_requested','approved','scheduled'].includes(action.status) && <>
        <label>Review note <span className="muted">Optional</span><input value={note} onChange={e => setNote(e.target.value)} maxLength={450} /></label>
        <div className="action-row">
          {!ready && <button className="button primary" disabled={!!busy} onClick={() => void change('Practice action approved', `/approvals/${action.id}/approve`, 'POST',{note})}><Check size={16} />Approve action</button>}
          <button className="button secondary" disabled={!!busy} onClick={() => void change('Revision requested', `/approvals/${action.id}/revise`, 'POST',{note})}>Request revision</button>
          <button className="button danger" disabled={!!busy} onClick={() => void change('Practice action rejected', `/approvals/${action.id}/reject`, 'POST',{note})}>Reject</button>
        </div>
      </>}
      {ready && !dirty && execute && action.channel === 'email' && (action.action === 'initial' ?
        <button className="button primary" disabled={!!busy} onClick={() => void change('Delivered to the local sandbox inbox', `/sandbox/email/${action.id}/execute`, 'POST')}><Inbox size={17} />Deliver to sandbox</button> :
        <div className="action-row followup"><label>Days after initial delivery<input type="number" min={0} max={30} value={days} onChange={e => setDays(Number(e.target.value))} /></label>
          <button className="button primary" disabled={!!busy} onClick={() => void change('Follow-up scheduled', `/outreach/actions/${action.id}/schedule`, 'POST', {days})}>Schedule follow-up</button></div>)}
      {action.channel === 'voice' && ready && can(props.actor, 'voice.execute') && <button className="button primary" onClick={() => props.navigate('/voice')}><Mic size={17} />Open practice voice</button>}
    </>}
  </div>
}

export function Outreach(props: AppProps & { approvals?: boolean }) {
  const { fundId, actor, notify, approvals } = props
  const [tab, setTab] = useState(approvals ? 'Pending review' : 'Drafts')
  const [current, setCurrent] = useState<string>()
  const [delivery, setDelivery] = useState<Delivery>()
  const [reply, setReply] = useState('')
  const [q, setQ] = useState('')
  const [filter, setFilter] = useState('')
  const runId = new URLSearchParams(window.location.search).get('run') ?? ''
  const execution = useData<Action[]>('/outreach/actions?' + query({ fund_id: fundId, run_id: runId }), 10_000)
  const inbox = useData<Delivery[]>(tab === 'Sandbox inbox' ? '/sandbox/inbox?' + query({ fund_id: fundId }) : null)
  const reviewTabs: Record<string,string[]> = {'Pending review':['pending','revision_requested'], Approved:['approved','scheduled'],
    Revisions:['revision_requested'], Rejected:['rejected']}
  const values = execution.data?.filter(item => (!filter || item.action === filter) && item.name.toLowerCase().includes(q.toLowerCase())
    && (approvals ? !reviewTabs[tab] || reviewTabs[tab].includes(item.status) : item.channel === 'email')) ?? []
  const selected = approvals ? execution.data?.find(action => action.id === current) : values.find(action => action.id === current) ?? values[0]
  function refresh() { execution.reload(); inbox.reload() }
  async function simulate(event: FormEvent) {
    event.preventDefault()
    if (!delivery) return
    try { await api(`/sandbox/inbox/${delivery.id}/reply`,'POST',{ message: reply }); setReply(''); notify('Simulated reply recorded'); refresh() }
    catch (error) { notify(messageOf(error), true) }
  }
  return <>
    <Header label="Relationships" title={approvals ? 'Approval centre' : 'Outreach studio'}
      detail={approvals ? 'Review each practice action before it can be executed.' : 'Review personalised messages, manage follow-ups, and inspect the local practice inbox.'}
      actions={<Pill tone="amber"><ShieldCheck size={14} />Sandbox only</Pill>} />
    <ErrorBox message={execution.error || inbox.error} />
    <div className="tabs page-tabs">{(approvals ? ['Pending review','Approved','Revisions','Rejected','All actions'] : ['Drafts','Sandbox inbox']).map(value =>
      <button className={value === tab ? 'active' : ''} key={value} onClick={() => setTab(value)}>{value}</button>)}</div>
    {tab !== 'Sandbox inbox' ? <>
      <div className="toolbar"><label className="searchbox"><Search size={17} /><input aria-label="Search outreach organisations" placeholder="Search organisation" value={q} onChange={e => setQ(e.target.value)} /></label>
        <select aria-label="Action type" value={filter} onChange={e => setFilter(e.target.value)}><option value="">All action types</option>
          <option value="initial">Initial email</option><option value="follow_up">Follow-up email</option>{approvals && <option value="voice">Practice voice</option>}</select></div>
      {!approvals && values.length && selected ? <div className="studio-layout">
        <Card className="studio-list"><div className="section-heading"><div><h2>Practice messages</h2><p>{values.length} actions</p></div></div>
          <ul>{values.map(item => <li key={item.id}><button aria-pressed={item.id === selected.id} onClick={() => setCurrent(item.id)}>
            <span><strong>{item.name}</strong><small>{actionLabel(item.action)}</small></span><Status value={item.status} />
          </button></li>)}</ul></Card>
        <Card className="studio-editor"><div className="section-heading"><div><h2>{selected.name}</h2><p>{actionLabel(selected.action)}</p></div></div>
          <ActionDetail key={selected.id} action={selected} props={props} refresh={refresh} /></Card>
        <Card className="studio-context"><div className="section-heading"><div><h2>Outreach context</h2><p>Practice only</p></div></div>
          {selected.strategy && <dl className="studio-facts"><dt>Suggested channel</dt><dd>{selected.strategy.channel}</dd>
            <dt>Role</dt><dd>{selected.strategy.role}</dd><dt>Rationale</dt><dd>{selected.strategy.rationale}</dd></dl>}
          <Pill tone="amber"><ShieldCheck size={13} />Approval required</Pill>
        </Card>
      </div> : <Card>{values.length ? <div className="table-wrap"><table><thead><tr><th>Organisation and action</th><th>Type</th><th>Status</th><th>Created</th><th></th></tr></thead>
        <tbody>{values.map(item => <tr key={item.id}><td><button className="table-name" onClick={() => setCurrent(item.id)}>
          <span className="avatar small">{item.channel === 'email' ? <Mail size={17} /> : <Mic size={17} />}</span>
          <span><strong>{item.name}</strong><small>{item.subject}</small></span></button></td><td>{actionLabel(item.action)}</td>
          <td><Status value={item.status} /></td><td>{dateLabel(item.created_at)}</td>
          <td><button className="icon-button" aria-label={`Review ${item.action} for ${item.name}`} onClick={() => setCurrent(item.id)}><ChevronRight size={18} /></button></td></tr>)}</tbody>
      </table></div> : <Empty title={execution.loading ? 'Loading actions' : 'No matching outreach actions'}
        detail="A completed research run creates an initial message and a follow-up for each ranked prospect." loading={execution.loading} />}</Card>}
    </> : <Card>{inbox.data?.length ? <div className="table-wrap"><table><thead><tr><th>Subject</th><th>Organisation</th><th>Practice destination</th><th>Delivered</th><th></th></tr></thead>
        <tbody>{inbox.data.map(item => <tr key={item.id}><td><strong>{item.subject}</strong></td><td>{item.name}</td><td>{item.destination}</td><td>{dateLabel(item.created_at,true)}</td>
          <td><button className="icon-button" aria-label={`Open sandbox message for ${item.name}`} onClick={() => {setDelivery(item); setReply('')}}><ChevronRight size={18} /></button></td></tr>)}</tbody>
      </table></div> : <Empty title={inbox.loading ? 'Loading sandbox inbox' : 'Sandbox inbox is empty'}
        detail="Approved practice emails are delivered here." loading={inbox.loading} />}</Card>}
    {approvals && selected && <Drawer title={selected.name} close={() => setCurrent(undefined)}><ActionDetail key={selected.id} action={selected} props={props} refresh={refresh} review /></Drawer>}
    {delivery && <Drawer title="Sandbox message" close={() => setDelivery(undefined)}><div className="stack">
      <Pill tone="amber">Local delivery</Pill><h3>{delivery.subject}</h3><p className="muted">To {delivery.destination} · {dateLabel(delivery.created_at,true)}</p>
      <pre className="message-text">{delivery.body}</pre>
      {can(actor, 'outreach.execute') && <form onSubmit={simulate} className="stack"><label>Simulated reply<textarea value={reply} onChange={e => setReply(e.target.value)} maxLength={550} rows={3} required placeholder="Add a clearly labelled practice reply" /></label>
        <button className="button secondary"><MessageSquareText size={16} />Record simulated reply</button></form>}
    </div></Drawer>}
  </>
}

const closed = ['completed','declined','cancelled','opted_out']

export function Voice(props: AppProps) {
  const { fundId, actor, notify, navigate } = props
  const canWrite = can(actor, 'voice.execute')
  const [orgId, setOrgId] = useState('')
  const [active, setActive] = useState<Session>()
  const [input, setInput] = useState('')
  const [busy, setBusy] = useState('')
  const [recording, setRecording] = useState(false)
  const [audioOn, setAudioOn] = useState(true)
  const [audioBusy, setAudioBusy] = useState(false)
  const [audioOfferFor, setAudioOfferFor] = useState('')
  const recorder = useRef<MediaRecorder | undefined>(undefined)
  const audioElement = useRef<HTMLAudioElement | undefined>(undefined)
  const playback = useRef(0)
  const captureVersion = useRef(0)
  const timer = useRef<number | undefined>(undefined)
  const recognition = useRef<BrowserRecognition | undefined>(undefined)
  const transcriptEnd = useRef<HTMLDivElement>(null)
  const investors = useData<{ items: Investor[] }>('/investors?' + query({ fund_id: fundId }))
  const actions = useData<Action[]>('/outreach/actions?' + query({ fund_id: fundId }), 6500)
  const sessions = useData<Session[]>('/voice/sessions?' + query({ fund_id: fundId }))
  const capabilities = useData<{ local_transcription: boolean; hosted_provider: string | null }>('/voice/capabilities')
  const hostedProvider = capabilities.data?.hosted_provider
  const hostedAudio = !!hostedProvider && active?.outcome.audio_provider === hostedProvider
  const voiceActions = actions.data?.filter(action => action.channel === 'voice') ?? []
  const organisation = investors.data?.items.find(item => item.id === orgId)
  const lines = active?.transcript ?? []
  const terminal = active && closed.includes(active.status)
  useEffect(() => () => { captureVersion.current += 1
    if (recorder.current?.state === 'recording') recorder.current.stop(); recognition.current?.stop()
    playback.current += 1
    if (audioElement.current) { audioElement.current.pause(); URL.revokeObjectURL(audioElement.current.src) }
    window.speechSynthesis?.cancel(); window.clearTimeout(timer.current) }, [])
  useEffect(() => { transcriptEnd.current?.scrollIntoView({ block: 'nearest' }) }, [lines.length])
  function interrupt() {
    playback.current += 1
    if (audioElement.current) { audioElement.current.pause(); URL.revokeObjectURL(audioElement.current.src); audioElement.current = undefined }
    window.speechSynthesis?.cancel(); setAudioBusy(false)
  }
  async function play(session: Session, i: number) {
    const line = session.transcript?.[i]
    if (!line || line.speaker !== 'Assistant') return
    interrupt()
    const sequence = playback.current
    const path = `/api/voice/sessions/${session.id}/speech/${i}`
    async function playFile(method: string) {
      const response = await fetch(path, { method })
      if (!response.ok) return false
      const blob = await response.blob()
      if (sequence !== playback.current) return true
      const source = URL.createObjectURL(blob)
      const track = new Audio(source)
      audioElement.current = track
      function finish() {
        URL.revokeObjectURL(source)
        if (sequence === playback.current) setAudioBusy(false)
      }
      track.onended = finish
      track.onerror = finish
      try { await track.play() } catch { finish(); return false }
      if (sequence === playback.current) setAudioBusy(true)
      return true
    }
    async function playHosted() {
      if (sequence !== playback.current) return
      if (session.status === 'conversation' && hostedProvider && session.outcome.audio_provider === hostedProvider) {
        if (await playFile('POST').catch(() => false)) return
      }
      if (sequence === playback.current && session.status === 'conversation') {
        setAudioOfferFor(session.id)
        notify('Audio playback is unavailable. The assistant’s reply is in the transcript.', true)
      }
    }
    if (await playFile('GET').catch(() => false) || sequence !== playback.current) return
    const voice = browserVoice()
    if (voice) {
      const utterance = new SpeechSynthesisUtterance(line.text)
      utterance.voice = voice
      utterance.lang = voice.lang
      utterance.onstart = () => { if (sequence === playback.current) setAudioBusy(true) }
      utterance.onend = () => { if (sequence === playback.current) setAudioBusy(false) }
      utterance.onerror = () => { if (sequence === playback.current) { setAudioBusy(false); void playHosted() } }
      window.speechSynthesis.speak(utterance)
    } else {
      await playHosted()
    }
  }

  function discardCapture() {
    captureVersion.current += 1
    window.clearTimeout(timer.current)
    if (recorder.current?.state === 'recording') recorder.current.stop()
    const recognizer = recognition.current
    if (recognizer?.abort) recognizer.abort()
    else recognizer?.stop()
    recognition.current = undefined
    setRecording(false)
  }

  async function allowAudio(allowed: boolean) {
    if (!active) return
    interrupt(); discardCapture(); setBusy('audio-consent')
    try {
      const session = await api<Session>(`/voice/sessions/${active.id}/audio-consent`, 'POST', { allowed })
      setActive(session)
      if (!allowed) setInput('')
    } catch (error) { notify(messageOf(error), true) } finally { setBusy('') }
  }
  function display(session: Session, say: boolean) {
    setActive(session); setInput(''); sessions.reload(); actions.reload()
    if (audioOn && say && session.transcript?.length) void play(session, session.transcript.length - 1)
  }
  async function request() {
    if (!organisation) return
    setBusy('request')
    try {
      await api('/voice/requests','POST',{ run_id: organisation.run_id, org_id: orgId })
      notify('Practice voice action is available in the approval centre'); actions.reload()
    } catch (error) { notify(messageOf(error),true) } finally { setBusy('') }
  }
  async function start(actionId: string) {
    setBusy('start')
    try { display(await api<Session>('/voice/sessions','POST',{action_id:actionId}), true) }
    catch (error) { notify(messageOf(error),true) } finally { setBusy('') }
  }
  async function open(sessionId: string) {
    interrupt()
    try { display(await api<Session>('/voice/sessions/' + sessionId),false) }
    catch (error) { notify(messageOf(error), true) }
  }
  async function send(text: string) {
    if (!active || !text.trim()) return
    interrupt(); discardCapture(); setBusy('turn')
    try { display(await api<Session>(`/voice/sessions/${active.id}/turn`,'POST',{ text, expected_entries: lines.length }), true) }
    catch (error) { notify(messageOf(error),true) } finally { setBusy('') }
  }
  async function end() {
    if (!active) return
    interrupt(); discardCapture()
    try { display(await api<Session>(`/voice/sessions/${active.id}/end`,'POST'), false) }
    catch (error) { notify(messageOf(error), true) }
  }
  async function capture() {
    if (!active || !active.consent || terminal) return
    if (recording) {
      if (recorder.current?.state === 'recording') recorder.current.stop()
      recognition.current?.stop()
      return
    }
    interrupt()
    const version = ++captureVersion.current
    const current = () => version === captureVersion.current
    const offerFallback = () => { if (current()) setAudioOfferFor(active.id) }
    setBusy('microphone')
    const localTranscription = !!capabilities.data?.local_transcription
    const useHosted = hostedAudio
    if ((localTranscription || useHosted) && navigator.mediaDevices?.getUserMedia) {
      try {
        const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
        if (!current()) { stream.getTracks().forEach(track => track.stop()); return }
        let media: MediaRecorder
        try { media = new MediaRecorder(stream) } catch (error) { stream.getTracks().forEach(track => track.stop()); throw error }
        const chunks: Blob[] = []
        recorder.current = media
        media.ondataavailable = event => { if (event.data.size) chunks.push(event.data) }
        media.onerror = () => {
          stream.getTracks().forEach(track => track.stop())
          if (current()) { offerFallback(); discardCapture(); notify('The microphone stopped recording. Try again or type your reply.', true) }
        }
        media.onstop = async () => {
          window.clearTimeout(timer.current)
          stream.getTracks().forEach(track => track.stop())
          if (!current()) return
          setRecording(false)
          setBusy('transcribe')
          try {
            const clip = new Blob(chunks, { type: media.mimeType })
            if (!clip.size) throw new Error('No speech was detected. Try again or type your reply.')
            const audio = useHosted ? await recordingWav(clip) : clip
            if (!current()) return
            const form = new FormData()
            form.append('audio', audio, useHosted ? 'practice-turn.wav' : 'practice-turn')
            const result = await api<{text:string}>(`/voice/sessions/${active.id}/transcribe${useHosted ? '?mode=gemini' : ''}`,'POST', form)
            if (!current()) return
            if (result.text) setInput(result.text)
            else notify('No speech was detected. Try again or type your reply.', true)
          } catch (error) { if (current()) { offerFallback(); notify(messageOf(error), true) } }
          finally { if (current()) setBusy('') }
        }
        try { media.start() } catch (error) { stream.getTracks().forEach(track => track.stop()); throw error }
        setRecording(true)
        timer.current = window.setTimeout(() => { if (media.state === 'recording') media.stop() }, 17_000)
      } catch { if (current()) notify('Microphone access failed. Check permissions or type your reply.', true) }
      finally { if (current()) setBusy('') }
      return
    }
    try {
      const recognizer = await onDeviceRecognition(() => { if (current()) setBusy('speech-pack') })
      if (!current()) return
      if (!recognizer) {
        offerFallback()
        if (!hostedProvider) notify('On-device English speech is unavailable. You can type your reply.',true)
        return
      }
      recognition.current = recognizer
      recognizer.onresult = event => { if (current()) setInput(event.results[0]?.[0]?.transcript ?? '') }
      recognizer.onerror = () => {
        if (current()) { setRecording(false); offerFallback(); notify('On-device speech could not capture audio. You can type or use available microphone options.',true) }
      }
      recognizer.onend = () => { if (current()) { recognition.current = undefined; setRecording(false) } }
      recognizer.start(); setRecording(true)
    } catch { if (current()) { offerFallback(); if (!hostedProvider) notify('On-device speech could not start. You can type your reply.',true) } }
    finally { if (current()) setBusy('') }
  }
  return <>
    <Header label="Relationships" title="AI voice practice" detail="Rehearse an investor conversation with a consenting participant and export the transcript."
      actions={<Pill tone="amber"><ShieldCheck size={14} />Browser practice only</Pill>} />
    <ErrorBox message={investors.error || actions.error || sessions.error} />
    <div className="workflow-grid voice-grid">
      <Card className="form-card"><div className="section-heading"><div><h2>Prepare a practice call</h2><p>Choose a verified prospect and request approval for this session.</p></div><span className="simple-icon"><Mic size={19} /></span></div>
        {canWrite && <div className="stack"><label>Practice organisation<select value={orgId} onChange={e => setOrgId(e.target.value)}><option value="">Select an organisation</option>
          {investors.data?.items.filter(item => !item.block).map(item => <option value={item.id} key={item.id}>{item.name}</option>)}</select></label>
          <button className="button primary" onClick={() => void request()} disabled={!organisation || !!busy}><ClipboardCheck size={17} />Request voice approval</button></div>}
        <div className="voice-actions">{voiceActions.map(action => <div className="voice-action" key={action.id}><span><strong>{action.name}</strong><Status value={action.status} /></span>
          {action.status === 'approved' && canWrite && <button className="button secondary" disabled={!!busy || recording} onClick={() => void start(action.id)}><Play size={15} />Start</button>}
          {['pending','revision_requested'].includes(action.status) && <button className="button secondary" onClick={() => navigate('/approvals')}>Review <ArrowRight size={15} /></button>}</div>)}</div>
        <div className="section-heading"><div><h2>Practice sessions</h2><p>Transcripts are labelled as practice data.</p></div></div>
        {sessions.data?.length ? <div className="voice-actions">{sessions.data.map(session => <div className="voice-action" key={session.id}>
          <span><strong>{session.organisation}</strong><small>{dateLabel(session.created_at,true)} · {pretty(session.status)}</small></span>
          <button className="icon-button" disabled={!!busy || recording} aria-label={`Open practice session for ${session.organisation}`} onClick={() => void open(session.id)}><ChevronRight size={18} /></button></div>)}</div>
          : <Empty title="No practice conversations yet" />}
      </Card>
      <Card className="conversation"><div className="section-heading"><div><h2>{active ? active.organisation : 'Conversation'}</h2><p>{active ? 'Practice transcript' : 'Live practice transcript and voice controls'}</p></div>
        {active ? <Status value={active.status} /> : <Pill>Awaiting session</Pill>}</div>
        {!active ? <Empty title="Start an approved call" detail="The assistant discloses its identity and asks for consent before continuing." /> : <>
          <div className="transcript" aria-live="polite">
            {lines.map((line,index) => <div className={`transcript-line ${line.speaker === 'Participant' ? 'participant' : ''}`} key={index}>
              <div><strong>{line.speaker}</strong><p>{line.text}</p></div>
              {line.speaker === 'Assistant' && <button className="icon-button" aria-label="Play assistant voice" onClick={() => void play(active,index)}><Volume2 size={17} /></button>}
            </div>)}<div ref={transcriptEnd} />
          </div>
          <div className="voice-controls"><span className="voice-indicator" role="status">
            <span aria-hidden="true" className={`voice-bars ${recording || audioBusy ? 'is-active' : ''}`}><i /><i /><i /><i /><i /></span>
            {recording ? 'Listening' : audioBusy ? 'Playing audio' : busy === 'speech-pack' ? 'Installing an English speech pack'
              : busy === 'transcribe' ? 'Transcribing' : 'Audio idle'}
          </span><label className="check-label"><input type="checkbox" checked={audioOn} onChange={e => {setAudioOn(e.target.checked); if (!e.target.checked) interrupt()}} />Speak responses</label>
            {audioBusy && <button className="button secondary" onClick={interrupt}><Square size={14} />Interrupt</button>}
            {!terminal && canWrite && <>
              {active.consent === 1 && <button className="button secondary" disabled={!!busy || recording} onClick={() => {
                if (window.confirm('Did the participant ask to opt out permanently?')) void send('Please do not contact me again')
              }}>Record opt-out</button>}
              {active.consent === 1 && <button className="button secondary" disabled={busy === 'turn' || busy === 'audio-consent'} onClick={() => {
                if (window.confirm('End the practice session and discard the participant’s responses?')) void send('I withdraw my consent')
              }}>Withdraw consent</button>}
              <button className="button danger" disabled={!!busy || recording} onClick={() => void end()}>End session</button>
            </>}</div>
          {active.status === 'awaiting_consent' && canWrite && <div className="notice neutral"><div><strong>Confirm participant consent</strong>
            <p>The participant decides whether to continue and save a text transcript. They can speak or type after consenting.</p>
            <div className="action-row"><button disabled={!!busy} className="button primary" onClick={() => void send('Yes, I consent')}>Consent and continue</button>
              <button disabled={!!busy} className="button secondary" onClick={() => void send('No')}>Decline</button></div></div></div>}
          {active.status === 'conversation' && canWrite && hostedProvider && (hostedAudio || audioOfferFor === active.id) &&
            <div className="notice neutral"><div><strong>{hostedAudio ? `${hostedProvider} audio enabled` : `Use ${hostedProvider} for audio?`}</strong>
              {hostedAudio ? <p>Microphone clips are sent to {hostedProvider} for transcription. Check the text before sending it.</p> :
                <p>With the participant’s permission, short microphone clips go to {hostedProvider} for transcription.
                  {` ${hostedProvider}`} can also read Axiom’s replies aloud when local playback is unavailable. Axiom saves the reviewed text transcript.</p>}
              <button type="button" className="button secondary" disabled={busy === 'audio-consent' || busy === 'turn'}
                onClick={() => void allowAudio(!hostedAudio)}>{hostedAudio ? `Disable ${hostedProvider} audio` : `Allow ${hostedProvider} audio`}</button>
            </div></div>}
          {active.status === 'conversation' && canWrite && <form className="voice-compose" onSubmit={e => {e.preventDefault(); void send(input)}}>
            <button type="button" className={`button secondary ${recording ? 'recording' : ''}`} onClick={() => void capture()} disabled={!!busy}
              aria-label={recording ? 'Stop microphone' : 'Start microphone'}>{recording ? <MicOff size={17} /> : <Mic size={17} />}</button>
            <input aria-label="Practice reply" value={input} onChange={e => setInput(e.target.value)} maxLength={650}
              placeholder={recording ? 'Speak now, then stop the microphone' : busy === 'transcribe' ? 'Transcribing…' : 'Review microphone text or type a reply'} />
            <button className="button primary" disabled={!!busy || recording || !input.trim()}>Send</button></form>}
          {terminal && <div className="stack outcome"><h3>Practice outcome</h3><p>{active.outcome.summary ?? 'The practice session has ended.'}</p>
            {active.outcome.next_action && <p>{active.outcome.next_action}</p>}
            {!!active.consent && <Download href={`/api/voice/sessions/${active.id}/transcript`}>Export transcript</Download>}</div>}
        </>}
      </Card>
    </div>
  </>
}

function RelationshipDetail({ record, props, refresh }: { record: Relation; props: AppProps; refresh: () => void }) {
  const { fundId, actor, notify } = props
  const history = useData<Event[]>(`/relationships/${record.org_id}/history?` + query({ fund_id: fundId }))
  const [stage, setStage] = useState(record.stage)
  const [interest, setInterest] = useState(record.interest)
  const [notes, setNotes] = useState(record.notes)
  const [owner, setOwner] = useState(record.owner)
  const [next, setNext] = useState(record.next_action)
  const [busy, setBusy] = useState(false)
  const writeable = can(actor, 'relationship.edit')
  const engagement = can(actor, 'outreach.read')
  async function save(event: FormEvent) {
    event.preventDefault()
    if (stage === 'Do Not Contact' && record.stage !== stage && !window.confirm('Apply a permanent opt-out across all funds and research runs?')) return
    setBusy(true)
    try {
      await api(`/relationships/${record.org_id}?` + query({fund_id:fundId}),'PATCH',{
        ...(stage !== record.stage ? {stage} : {}), ...(interest !== record.interest ? {interest} : {}), notes, owner, next_action: next,
      })
      notify('Relationship updated'); history.reload(); refresh()
    } catch (error) { notify(messageOf(error),true) } finally { setBusy(false) }
  }
  return <div className="stack"><div className="chips"><Pill>{record.category}</Pill><Pill tone="amber">{engagement ? "Practice engagement" : "Research record"}</Pill></div>
    {engagement && <form onSubmit={save} className="stack"><div className="form-grid">
      <label>Pipeline stage<select disabled={!writeable || record.stage === 'Do Not Contact'} value={stage} onChange={e => setStage(e.target.value)}>
        {stages.map(v => <option key={v}>{v}</option>)}</select></label>
      <label>Practice interest<select disabled={!writeable || record.stage === 'Do Not Contact'} value={interest} onChange={e => setInterest(e.target.value)}>
        {['Unknown','Hot','Warm','Cold','Do Not Contact'].filter(v => v !== 'Do Not Contact' || record.interest === v).map(v => <option key={v}>{v}</option>)}</select></label></div>
      <label>Assigned analyst<input value={owner} onChange={e => setOwner(e.target.value)} disabled={!writeable} maxLength={90} /></label>
      <label>Next action<input value={next} onChange={e => setNext(e.target.value)} disabled={!writeable} maxLength={240} /></label>
      <label>Practice notes<textarea value={notes} onChange={e => setNotes(e.target.value)} disabled={!writeable} rows={3} maxLength={1400} /></label>
      {writeable && <button className="button primary" disabled={busy}>Save relationship</button>}
    </form>}{engagement && <div className="stack">
      <p>Last practice interaction {dateLabel(record.last_interaction, true)} · Follow-up {dateLabel(record.follow_up_due, true)}</p>
      {record.latest_action_status && <p>Latest practice action <Status value={record.latest_action_status} /></p>}
      {record.contact_route && <a className="source-link" href={record.contact_route} target="_blank" rel="noopener noreferrer">Published organisational contact route</a>}
      {(record.reported_capacity || record.reported_timeline) && <p>Participant reported {record.reported_capacity || 'an unspecified capacity'} · {record.reported_timeline || 'timeline unknown'}.</p>}
      {record.decision_role && <p>Decision-maker role · {record.decision_role}</p>}
      {record.call_summary && <p>{record.call_summary}</p>}
    </div>}<h3>Activity timeline</h3><ErrorBox message={history.error} />
    {history.data?.length ? <ul className="event-list">{history.data.map(item => <li key={item.id}><div className="inline-between"><strong>{item.action}</strong>
      <Pill tone={item.provenance === 'live' ? 'green' : 'amber'}>{item.provenance}</Pill></div><p>{item.detail}</p><small>{dateLabel(item.created_at,true)}</small></li>)}</ul> :
      <Empty title={history.loading ? 'Loading activity' : 'No relationship activity'} loading={history.loading} />}
  </div>
}

export function Relationships(props: AppProps) {
  const { actor, fundId } = props
  const engagement = can(actor, 'outreach.read')
  const [q, setQ] = useState('')
  const [stage, setStage] = useState('')
  const [category, setCategory] = useState('')
  const [channel, setChannel] = useState('')
  const [selected, setSelected] = useState('')
  const [view, setView] = useState('Table')
  const filters = query({ fund_id: fundId, q, stage, category, channel: engagement ? channel : undefined })
  const data = useData<Relation[]>('/relationships?' + filters)
  const directory = useData<{categories: string[]}>('/investors?' + query({ fund_id: fundId }))
  const current = data.data?.find(item => item.org_id === selected)
  const groups = new Map<string,Relation[]>()
  for (const item of data.data ?? []) {
    const group = groups.get(item.stage) ?? []
    group.push(item)
    groups.set(item.stage,group)
  }
  return <>
    <Header label="Relationships" title="Relationship tracker" detail={engagement ? "Review research activity, practice engagement and follow-up decisions." : "Review organisations with recorded public research."}
      actions={engagement && <Download href={'/api/relationships/export?' + filters}>Export tracker CSV</Download>} />
    <ErrorBox message={data.error} />
    <div className="toolbar"><label className="searchbox"><Search size={17} /><input aria-label="Search relationships" value={q} onChange={e => setQ(e.target.value)} placeholder="Search organisation" /></label>
      <select aria-label="Relationship stage" value={stage} onChange={e => setStage(e.target.value)}><option value="">All stages</option>{(engagement ? stages : ['Verified']).map(v => <option key={v}>{v}</option>)}</select>
      <select aria-label="Investor category" value={category} onChange={e => setCategory(e.target.value)}><option value="">All categories</option>{directory.data?.categories.map(v => <option key={v}>{v}</option>)}</select>
      {engagement && <select aria-label="Practice channel" value={channel} onChange={e => setChannel(e.target.value)}><option value="">All channels</option><option value="email">Email</option><option value="voice">Voice</option></select>}</div>
    <div className="tabs page-tabs" aria-label="Relationship view">{['Table','Pipeline board'].map(option =>
      <button key={option} className={view === option ? 'active' : ''} aria-pressed={view === option} onClick={() => setView(option)}>{option}</button>)}</div>
    {view === 'Pipeline board' && data.data?.length ? <div className="relationship-board">
      {stages.filter(value => (!stage || value === stage) && groups.has(value)).map(value => <section className="board-column" key={value}>
        <div><h2>{value === 'Test contacted' ? 'Practice contact recorded' : value}</h2><span>{groups.get(value)?.length}</span></div>
        <ul>{(groups.get(value) ?? []).map(item => <li key={item.org_id}><button onClick={() => setSelected(item.org_id)}>
          <strong>{item.name}</strong><small>{item.category}</small>
          {item.next_action && <p>{item.next_action}</p>}
        </button></li>)}</ul></section>)}
    </div> : <Card>{data.data?.length ? <div className="table-wrap"><table><thead><tr><th>Organisation</th><th>Stage</th><th>Practice interest</th><th>Assigned analyst</th><th>Updated</th><th></th></tr></thead>
      <tbody>{data.data.map(item => <tr key={item.org_id}><td><button className="table-name" onClick={() => setSelected(item.org_id)}>
        <span className="avatar small">{initials(item.name)}</span><span><strong>{item.name}</strong><small>{item.category}</small></span></button></td>
        <td><Status value={item.stage} /></td><td>{item.interest}</td><td>{item.owner || '—'}</td><td>{dateLabel(item.updated_at)}</td>
        <td><button className="icon-button" aria-label={`Open relationship for ${item.name}`} onClick={() => setSelected(item.org_id)}><ChevronRight size={18} /></button></td></tr>)}
      </tbody></table></div> : <Empty title={data.loading ? 'Loading relationships' : 'No relationships match your filters'} loading={data.loading} />}</Card>}
    {current && <Drawer title={current.name} close={() => setSelected('')}><RelationshipDetail key={current.org_id} record={current} props={props} refresh={data.reload} /></Drawer>}
  </>
}

export function Controls({ actor, notify }: AppProps) {
  const [kind, setKind] = useState('excluded')
  const [value, setValue] = useState('')
  const [reason, setReason] = useState('')
  const canWrite = can(actor, 'safety.exclude')
  const blocks = useData<Block[]>('/safety/blocks')
  const audit = useData<{id:number;user_id:string|null;event:string;entity:string;detail:string;created_at:string}[]>(
    '/system/audit')
  async function add(event: FormEvent) {
    event.preventDefault()
    if (kind === 'opted_out' && !window.confirm('Record a permanent opt-out across all research runs?')) return
    try { await api(`/safety/${kind}`,'POST',{value,reason:reason || 'Manual review'}); setValue(''); setReason(''); blocks.reload(); audit.reload(); notify('Suppression recorded') }
    catch (error) { notify(messageOf(error),true) }
  }
  return <>
    <Header label="Research & controls" title="Safety & audit" detail={canWrite ? "Manage cross-run exclusions, permanent opt-outs and the review trail." : "Read the suppression register and investment workflow audit events."} />
    <ErrorBox message={blocks.error || audit.error} />
    {canWrite && <Card className="form-card"><div className="section-heading"><div><h2>Suppress an organisation</h2><p>Existing pending actions are cancelled when a suppression applies.</p></div></div>
      <form onSubmit={add}><div className="filter-grid"><label>Suppression type<select value={kind} onChange={e => setKind(e.target.value)}>
        <option value="excluded">Global exclusion</option><option value="opted_out">Permanent opt-out</option></select></label>
        <label>Organisation name or domain<input value={value} required maxLength={180} onChange={e => setValue(e.target.value)} /></label>
        <label>Reason<input value={reason} maxLength={450} onChange={e => setReason(e.target.value)} /></label></div>
        <div className="form-actions"><button className="button primary"><Shield size={16} />Add suppression</button></div></form></Card>}
    <Card className="spaced"><div className="section-heading padded"><h2>Suppression register</h2></div>
      {blocks.data?.length ? <div className="table-wrap"><table><thead><tr><th>Organisation</th><th>Type</th><th>Reason</th><th>Recorded</th></tr></thead>
        <tbody>{blocks.data.map((row,i) => <tr key={i}><td><strong>{row.value}</strong></td><td><Status value={row.kind} /></td><td>{row.reason}</td><td>{dateLabel(row.created_at,true)}</td></tr>)}</tbody></table></div> :
        <Empty title={blocks.loading ? 'Loading suppressions' : 'No global suppressions recorded'} loading={blocks.loading} />}</Card>
    {audit.data && <Card className="spaced"><div className="section-heading padded"><h2>Audit trail</h2></div>
      <div className="table-wrap"><table><thead><tr><th>Event</th><th>Actor</th><th>Detail</th><th>Recorded</th></tr></thead>
        <tbody>{audit.data.map(row => <tr key={row.id}><td><strong>{row.event}</strong></td><td>{row.user_id || 'system'}</td><td>{row.detail || row.entity}</td><td>{dateLabel(row.created_at,true)}</td></tr>)}</tbody>
      </table></div></Card>}
  </>
}
