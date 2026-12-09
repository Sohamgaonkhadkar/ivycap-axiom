import { useCallback, useEffect, useState } from 'react'

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const params: RequestInit = { method, credentials: 'same-origin' }
  if (body instanceof FormData) params.body = body
  else if (body !== undefined) {
    params.body = JSON.stringify(body)
    params.headers = { 'Content-Type': 'application/json' }
  }
  const response = await fetch('/api' + path, params)
  if (response.status === 401 && !path.startsWith('/auth/')) window.dispatchEvent(new Event('axiom-session-expired'))
  if (!response.headers.get('Content-Type')?.includes('application/json')) {
    throw new Error('The Axiom service did not return an API response. Check the backend connection.')
  }
  const data = await response.json()
  if (!response.ok) {
    const detail = data.detail
    throw new Error(typeof detail === 'string' ? detail : detail?.[0]?.msg ?? 'The request could not be completed.')
  }
  return data as T
}

export function useData<T>(path: string | null, poll?: number) {
  const [view, setView] = useState<{path:string; data?:T; error?:string; loading:boolean}>()
  const [revision, setRevision] = useState(0)
  const reload = useCallback(() => setRevision(value => value + 1), [])
  useEffect(() => {
    if (!path) return
    let current = true
    let inFlight = false
    const refresh = async (showLoading: boolean) => {
      if (inFlight) return
      inFlight = true
      if (showLoading) setView(previous => ({ ...(previous?.path === path ? previous : {}), path, loading:true }))
      try {
        const result = await api<T>(path)
        if (current) setView({path,data:result,loading:false})
      } catch (failure) {
        if (current) setView(previous => ({ ...(previous?.path === path ? previous : {}), path, error:messageOf(failure), loading:false }))
      } finally { inFlight = false }
    }
    void refresh(true)
    const timer = poll ? window.setInterval(() => void refresh(false), poll) : undefined
    return () => { current = false; window.clearInterval(timer) }
  }, [path, revision, poll])
  const visible = view?.path === path ? view : undefined
  return {data:visible?.data, error:visible?.error ?? '', loading:Boolean(path) && (visible?.loading ?? true), reload}
}

export const messageOf = (error: unknown) => error instanceof Error ? error.message : 'The request could not be completed.'
export const pretty = (value: string) => value.replaceAll('_', ' ').replace(/^./, character => character.toUpperCase())
export const dateLabel = (value?: string | null, time = false) => value ? new Intl.DateTimeFormat('en-IN', {
  timeZone: 'Asia/Kolkata', day: 'numeric', month: 'short', year: 'numeric',
  ...(time ? { hour: 'numeric', minute: '2-digit' } : {}),
}).format(new Date(value.length === 10 ? value + 'T12:00:00+05:30' : value)) : '—'
export const fmt = (value: number) => new Intl.NumberFormat('en-IN').format(value)
export const query = (params: Record<string, string | number | boolean | undefined>) =>
  new URLSearchParams(Object.entries(params).filter(([, value]) => value !== undefined && value !== '')
    .map(([key, value]) => [key, String(value)])).toString()
export const initials = (name: string) => name.split(/\s+/).filter(Boolean).slice(0, 2).map(part => part[0]).join('').toUpperCase()

export type AnalyticsSource = 'synthetic' | 'live' | 'practice'
export const analyticsLabels: Record<AnalyticsSource,string> = {
  synthetic:'Synthetic operations', live:'Live research', practice:'Practice outreach'
}
export type Actor = { id: string; username: string; role: string; role_label: string; permissions: string[]; pages: string[]; analytics_sources: AnalyticsSource[] }
export const can = (actor: Actor, permission: string) => actor.permissions.includes(permission)
export type FundFacts = {
  score_weights?: Record<string, number>;
  name: string; manager: string; location: string; type: string; objective: string; target_crore: number;
  minimum_crore: number; geography: string; stages: string; loan_crore: string; duration_months: string;
  sectors: string; placement: string; status: string
}
export type Fund = { id: string; name: string; facts: FundFacts; created_at: string }
export type Progress = { stage: string; detail: string; created_at: string }
export type Counts = {
  candidates: number; verified: number; ranked: number; claims: number; sources: number;
  rejected: number; duplicates: number; possible_duplicates: number; blocked: number;
  elapsed_seconds?: number; source_failures?: Record<string, string>
  diligence_ranks_by_role?: Record<string, number>; confirmed_eligible?: number
}
export type ParsedBrief = { interpretation_mode?: string; mandate?: string; geographies?: string[]; scope: string; categories: string[]; minimum_crore: number; sectors: string[]; exclusions: string[]; target: number; queries: string[] }
export type Run = { can_resume?: boolean; id: string; user_id: string; status: string; stage: string; brief: string; parsed: ParsedBrief; counts: Partial<Counts>; target: number; created_at: string; events?: Progress[] }
export type Strategy = { channel: string; role: string; angle: string; rationale: string; next: string; sources: string[]; prospect_type?: string }
export type Investor = {
  id: string; run_id: string; name: string; domain: string; category: string; region: string; kind: string;
  website: string; activity_status: string; verified_at: string; score: number; position: number | null; eligibility: string;
  breakdown: Record<string, number>; missing: string[]; explanation: string; strategy: Strategy; block: string | null
}
export type Claim = { id: number; type: string; value: string; url: string; title: string; excerpt: string; published_at: string | null;
  retrieved_at: string; reliability: string; status: string; confidence: string }
export type Action = { id: string; org_id: string; run_id: string; action: string; channel: string; subject: string; body: string;
  status: string; name: string; created_at: string; position: number | null; strategy: Strategy | null; approved_by?: string; approved_at?: string;
  approved_destination?: string; due_at?: string; decision_note?: string; version: number; block: string | null }
export type Session = { id: string; organisation: string; action_id: string; status: string; consent: number; created_at: string; ended_at?: string;
  transcript?: {speaker: string; text: string; at: string}[];
  outcome: { interest: string; summary?: string; commitment?: string; timeline?: string; objections: string[]; next_action?: string;
    meeting: boolean; follow_up: boolean; audio_provider?: string }
}
export type AppProps = { fundId: string; fund?: Fund; actor: Actor; notify: (message: string, error?: boolean) => void; navigate: (path: string) => void }

export type Analytics = {
  series: { period: string; value: number }[];
  metric: string;
  provenance: AnalyticsSource;
  start: string;
  end: string;
  totals: Record<string, number | null>;
  available: boolean;
  filters: Record<string,string>;
}

export function reportingLabel(value: string) {
  return ({reviewed: 'Organisation reviews', organisations_verified: 'Distinct identities verified',
    organisations_contacted: 'Organisations represented in practice', response_rate: 'Simulated reply rate',
    meeting_rate: 'Practice meeting rate'} as Record<string,string>)[value] ?? pretty(value)
}

export const reportingValue = (key: string, value: number | null, format = fmt) =>
  value === null ? 'Unavailable' : `${format(value)}${key.endsWith('rate') ? '%' : ''}`

export function exportOperations(data: Analytics) {
  const report = ['# IvyCap Axiom operations report', '', `Period ${dateLabel(data.start)} to ${dateLabel(data.end)} IST`,
    `Data source ${data.provenance}`, ...Object.entries(data.filters).map(([key,value]) => `${pretty(key)} ${value}`), '',
    ...Object.entries(data.totals).map(([key, value]) => `- ${reportingLabel(key)}: ${reportingValue(key, value, String)}`),
    '', `## ${data.metric}`, ...(data.available ? data.series.map(point => `- ${point.period}: ${point.value}`) :
      ['No records are available for this fund and data source.'])].join('\n')
  const url = URL.createObjectURL(new Blob([report], {type:'text/markdown;charset=utf-8'}))
  const anchor = document.createElement('a')
  anchor.href = url
  anchor.download = `axiom-${data.provenance}-${data.start}-${data.end}.md`
  anchor.click()
  window.setTimeout(() => URL.revokeObjectURL(url), 1000)
}
