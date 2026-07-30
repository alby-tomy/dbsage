import { useEffect, useState } from 'react'
import { api } from '../lib/api'
import type { BaselineEntry, DashboardSummary, DayActivity } from '../lib/api'
import StatCard from '../components/StatCard'
import EvalTrendChart from '../components/EvalTrendChart'
import PassRateMeter from '../components/PassRateMeter'
import ActivityChart from '../components/ActivityChart'
import { DatabaseIcon, CheckCircleIcon, AlertTriangleIcon, ZapIcon, UsersIcon, BoxIcon } from '../components/icons'
import './Dashboard.css'

function timeAgo(iso: string | null): string {
  if (!iso) return 'never'
  const ms = Date.now() - new Date(iso).getTime()
  const mins = Math.round(ms / 60000)
  if (mins < 1) return 'just now'
  if (mins < 60) return `${mins}m ago`
  const hours = Math.round(mins / 60)
  if (hours < 24) return `${hours}h ago`
  return `${Math.round(hours / 24)}d ago`
}

export default function Dashboard() {
  const [summary, setSummary] = useState<DashboardSummary | null>(null)
  const [history, setHistory] = useState<BaselineEntry[] | null>(null)
  const [activity, setActivity] = useState<DayActivity[] | null>(null)
  const [error, setError] = useState<string | null>(null)

  useEffect(() => {
    let cancelled = false
    Promise.all([api.dashboardSummary(), api.evalHistory(1, 20), api.dashboardActivity(14)])
      .then(([s, h, a]) => {
        if (cancelled) return
        setSummary(s)
        setHistory(h.items)
        setActivity(a.days)
      })
      .catch((err: Error) => {
        if (!cancelled) setError(err.message)
      })
    return () => {
      cancelled = true
    }
  }, [])

  if (error) {
    return (
      <div className="page-header">
        <h1>Dashboard</h1>
        <p className="state-note error">
          Couldn't reach the backend — {error}. Is `python -m uvicorn backend.main:app --port 8000` running?
        </p>
      </div>
    )
  }

  if (!summary || !history || !activity) {
    return (
      <div className="page-header">
        <h1>Dashboard</h1>
        <p className="state-note">Loading…</p>
      </div>
    )
  }

  const latest = summary.latest_eval

  return (
    <div>
      <div className="page-header">
        <h1>Dashboard</h1>
        <p>
          {summary.dbs_covered.count} databases covered &middot; knowledge base
          last ingested {timeAgo(summary.knowledge_base.last_ingested_at)}
        </p>
      </div>

      <div className="stat-card-row">
        <StatCard
          label="DBs Covered"
          value={summary.dbs_covered.count}
          sub={summary.dbs_covered.list.join(', ')}
          icon={<DatabaseIcon />}
        />
        <StatCard
          label="Latest Eval Correctness"
          value={latest ? `${latest.adjusted_pct}%` : '—'}
          sub={latest ? `${latest.raw_pct}% raw · ${latest.version} (${latest.status})` : 'no baseline recorded'}
          tone={latest?.status === 'canonical' ? 'good' : latest?.status === 'gated' ? 'critical' : undefined}
          icon={<CheckCircleIcon />}
        />
        <StatCard
          label="Category A / B Open"
          value={
            <span>
              <span className="tone-good">{summary.incidents.category_a_open}</span>
              {' / '}
              <span className="tone-warn">{summary.incidents.category_b_open}</span>
            </span>
          }
          sub="fixable (A) / tracked model limits (B)"
          icon={<AlertTriangleIcon />}
          iconTone="warn"
        />
        <StatCard
          label="Cache Hit Rate"
          value={summary.cache.hit_rate !== null ? `${Math.round(summary.cache.hit_rate * 100)}%` : '—'}
          sub={`${summary.cache.hits}/${summary.cache.total_queries} live queries`}
          icon={<ZapIcon />}
          iconTone="accent-2"
        />
        <StatCard
          label="Active Tutor Sessions"
          value={summary.tutor_sessions.active}
          sub={`${summary.tutor_sessions.total} total`}
          icon={<UsersIcon />}
          iconTone="accent-2"
        />
        <StatCard
          label="Active Sandbox Sessions"
          value={summary.sandbox_sessions.docker_available ? summary.sandbox_sessions.active : '—'}
          sub={summary.sandbox_sessions.docker_available ? 'live Docker containers' : 'Docker not reachable'}
          icon={<BoxIcon />}
        />
      </div>

      <div className="chart-row">
        <EvalTrendChart baselines={history} />
        <PassRateMeter baseline={latest} />
      </div>

      <div className="chart-row chart-row-secondary">
        <ActivityChart days={activity} />
        <div className="untracked-card card">
          <h3>Evaluation type breakdown</h3>
          <p>
            Not shown — DBSage doesn't tag baseline entries by question type yet, so
            this would have to be fabricated to fill the space. Rather than invent a
            distribution, this card stays honest about what isn't tracked (see
            PROJECT.md, Rule 6/7: never present unsupported numbers as real).
          </p>
        </div>
      </div>
    </div>
  )
}
