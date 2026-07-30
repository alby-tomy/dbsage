import { useState } from 'react'
import type { DayActivity } from '../lib/api'
import './ActivityChart.css'

const W = 640
const H = 180
const PAD = { top: 10, right: 12, bottom: 26, left: 12 }
const BAR_MAX = 24 // dataviz marks spec: bars capped, never fill the slot

export default function ActivityChart({ days }: { days: DayActivity[] }) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null)
  const plotW = W - PAD.left - PAD.right
  const plotH = H - PAD.top - PAD.bottom
  const slot = plotW / Math.max(days.length, 1)
  const barW = Math.min(BAR_MAX, slot * 0.55)
  const max = Math.max(1, ...days.map((d) => d.queries))
  const yFor = (v: number) => PAD.top + plotH - (v / max) * plotH
  const total = days.reduce((s, d) => s + d.queries, 0)
  const hovered = hoverIdx !== null ? days[hoverIdx] : null

  return (
    <div className="activity-chart card">
      <div className="activity-chart-head">
        <div>
          <h3>Query activity</h3>
          <p>Real /ask calls per day, from the live semantic-cache event log</p>
        </div>
        <span className="activity-total mono">{total} in {days.length}d</span>
      </div>

      {total === 0 ? (
        <p className="state-note">No /ask calls logged yet in this window.</p>
      ) : (
        <svg viewBox={`0 0 ${W} ${H}`} className="activity-svg" role="img" aria-label="Query volume per day">
          <line x1={PAD.left} x2={W - PAD.right} y1={PAD.top + plotH} y2={PAD.top + plotH} className="activity-baseline" />
          {days.map((d, i) => {
            const cx = PAD.left + slot * i + slot / 2
            const y = yFor(d.queries)
            const h = PAD.top + plotH - y
            return (
              <g key={d.date}>
                <rect
                  x={cx - barW / 2}
                  y={d.queries === 0 ? PAD.top + plotH - 1 : y}
                  width={barW}
                  height={d.queries === 0 ? 1 : h}
                  rx={3}
                  fill={hoverIdx === i ? 'var(--accent-ink)' : 'var(--accent)'}
                />
                <rect
                  x={cx - slot / 2}
                  y={PAD.top}
                  width={slot}
                  height={plotH}
                  fill="transparent"
                  onMouseEnter={() => setHoverIdx(i)}
                  onMouseLeave={() => setHoverIdx((cur) => (cur === i ? null : cur))}
                />
                {(i === 0 || i === days.length - 1 || i % Math.ceil(days.length / 6) === 0) && (
                  <text x={cx} y={H - 8} className="activity-x-label">
                    {d.date.slice(5)}
                  </text>
                )}
              </g>
            )
          })}
        </svg>
      )}

      {hovered && (
        <div className="activity-tooltip">
          <strong>{hovered.date}</strong>
          <span>
            <b className="mono">{hovered.queries}</b> queries &middot; <b className="mono">{hovered.cache_hits}</b> cache hits
          </span>
        </div>
      )}
    </div>
  )
}
