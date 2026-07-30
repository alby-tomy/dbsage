// Typed client for DBSage's backend (PROJECT.md Section 10). Shapes here
// match what the live endpoints actually return, verified during backend
// checkpoint testing — not guessed from the spec prose.

export interface BaselineEntry {
  version: string
  date: string
  entries: number
  on_kb_entries: number
  dbs_covered: string[]
  raw_pct: number
  adjusted_pct: number
  status: 'canonical' | 'gated' | 'historical'
  annotation: string
  report_file: string
}

export interface DashboardSummary {
  dbs_covered: { count: number; list: string[] }
  latest_eval: BaselineEntry | null
  incidents: { category_a_open: number; category_b_open: number }
  cache: { total_queries: number; hits: number; hit_rate: number | null }
  tutor_sessions: { active: number; total: number }
  sandbox_sessions: { active: number; docker_available: boolean }
  knowledge_base: { total_chunks: number; last_ingested_at: string | null }
  computed_at: string
}

export interface Pagination {
  page: number
  page_size: number
  total_items: number
  total_pages: number
}

export interface EvalHistoryResponse {
  items: BaselineEntry[]
  pagination: Pagination
  current_canonical: string | null
}

export interface KnowledgeBaseStats {
  last_ingested_at: string | null
  total_chunks: number
  per_db: Record<string, { chunks: number; versions: string[]; topics: string[] }>
}

export interface DayActivity {
  date: string
  queries: number
  cache_hits: number
}

export interface DashboardActivity {
  days: DayActivity[]
}

async function getJSON<T>(path: string): Promise<T> {
  const res = await fetch(path)
  if (!res.ok) {
    const body = await res.text().catch(() => '')
    throw new Error(`${path} -> ${res.status}: ${body || res.statusText}`)
  }
  return res.json() as Promise<T>
}

export const api = {
  dashboardSummary: () => getJSON<DashboardSummary>('/api/dashboard/summary'),
  evalHistory: (page = 1, pageSize = 20) =>
    getJSON<EvalHistoryResponse>(`/api/eval/history?page=${page}&page_size=${pageSize}`),
  knowledgeBaseStats: () => getJSON<KnowledgeBaseStats>('/api/knowledge-base/stats'),
  dashboardActivity: (days = 14) => getJSON<DashboardActivity>(`/api/dashboard/activity?days=${days}`),
}
