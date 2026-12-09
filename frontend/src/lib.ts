import { useCallback, useEffect, useState } from 'react'

export async function api<T>(path: string, method = 'GET', body?: unknown): Promise<T> {
  const params: RequestInit = { method, credentials: 'same-origin' }
  if (body instanceof FormData) params.body = body
  else if (body !== undefined) {
    params.body = JSON.stringify(body)
    params.headers = { 'Content-Type': 'application/json' }
  }
  const response = await fetch('/api' + path, params)
  const data = await response.json()
  if (!response.ok) {
    const detail = data.detail
    throw new Error(typeof detail === 'string' ? detail : detail?.[0]?.msg ?? 'The request could not be completed.')
  }
  return data as T
}

export function useData<T>(path: string | null, poll?: number) {
  const [data, setData] = useState<T>()
  const [error, setError] = useState('')
  const [loading, setLoading] = useState(Boolean(path))
  const [revision, setRevision] = useState(0)
  const reload = useCallback(() => setRevision(value => value + 1), [])
  useEffect(() => {
    if (!path) return
    let current = true
    const refresh = async (showLoading: boolean) => {
      if (showLoading) setLoading(true)
      try {
        const result = await api<T>(path)
        if (current) { setData(result); setError('') }
      } catch (failure) {
        if (current) setError(messageOf(failure))
      } finally {
        if (current) setLoading(false)
      }
    }
    void refresh(true)
    const timer = poll ? window.setInterval(() => void refresh(false), poll) : undefined
    return () => { current = false; window.clearInterval(timer) }
  }, [path, revision, poll])
  return { data, error, loading, reload, setData }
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

export type Actor = { id: string; username: string; role: string }
export type FundFacts = {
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
}
export type ParsedBrief = { scope: string; categories: string[]; minimum_crore: number; sectors: string[]; exclusions: string[]; target: number; queries: string[] }
export type Run = { id: string; status: string; stage: string; brief: string; parsed: ParsedBrief; counts: Partial<Counts>; target: number; created_at: string; events?: Progress[] }
export type Strategy = { channel: string; role: string; angle: string; rationale: string; next: string; sources: string[] }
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
  outcome: { interest: string; summary?: string; commitment?: string; timeline?: string; objections: string[]; next_action?: string; meeting: boolean; follow_up: boolean }
}
export type AppProps = { fundId: string; fund?: Fund; actor: Actor; notify: (message: string, error?: boolean) => void; navigate: (path: string) => void }
