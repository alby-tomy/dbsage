import { useState } from 'react'
import type { BaselineEntry } from '../lib/api'
import './EvalTrendChart.css'

// Validated 2026-07 against this app's dark chart surface (#121a1f) via
// dataviz's scripts/validate_palette.js — see chat log for the run. Fixed
// categorical order: slot 1 (blue) = the headline metric, slot 2 (orange) =
// the secondary one. Never reassigned by filtering/rank.
const SERIES = {
  adjusted: '#3987e5',
  raw: '#d95926',
}
const STATUS_RING: Record<BaselineEntry['status'], string> = {
  canonical: 'var(--good)',
  gated: 'var(--critical)',
  historical: 'var(--text-faint)',
}

const Y_MIN = 75
const Y_MAX = 100
const GATE_PCT = 90 // MVP Definition of Done threshold, PROJECT.md Section 2

const W = 640
const H = 260
const PAD = { top: 16, right: 20, bottom: 34, left: 38 }

export default function EvalTrendChart({ baselines }: { baselines: BaselineEntry[] }) {
  const [hoverIdx, setHoverIdx] = useState<number | null>(null)
  if (baselines.length === 0) return null

  // baselines arrives newest-first from the API; the chart reads oldest-first.
  const points = [...baselines].reverse()
  const plotW = W - PAD.left - PAD.right
  const plotH = H - PAD.top - PAD.bottom
  const xFor = (i: number) =>
    points.length === 1 ? PAD.left + plotW / 2 : PAD.left + (i / (points.length - 1)) * plotW
  const yFor = (pct: number) =>
    PAD.top + plotH - ((Math.max(Y_MIN, Math.min(Y_MAX, pct)) - Y_MIN) / (Y_MAX - Y_MIN)) * plotH

  const linePath = (key: 'adjusted_pct' | 'raw_pct') =>
    points.map((p, i) => `${i === 0 ? 'M' : 'L'} ${xFor(i)} ${yFor(p[key])}`).join(' ')

  // Gradient fill under the headline (adjusted %) series only — the second
  // series stays a plain line so the fill doesn't compete for attention with
  // two overlapping areas.
  const areaPath =
    linePath('adjusted_pct') +
    ` L ${xFor(points.length - 1)} ${PAD.top + plotH} L ${xFor(0)} ${PAD.top + plotH} Z`

  const gridlines = [75, 80, 85, 90, 95, 100]
  const hovered = hoverIdx !== null ? points[hoverIdx] : null

  return (
    <div className="trend-chart card">
      <div className="trend-chart-head">
        <div>
          <h3>Eval correctness by baseline version</h3>
          <p>Human-adjusted vs. raw automated score, each point a real eval run</p>
        </div>
        <div className="trend-legend">
          <span className="legend-item">
            <span className="legend-swatch" style={{ background: SERIES.adjusted }} />
            Adjusted %
          </span>
          <span className="legend-item">
            <span className="legend-swatch" style={{ background: SERIES.raw }} />
            Raw %
          </span>
        </div>
      </div>

      <svg viewBox={`0 0 ${W} ${H}`} className="trend-svg" role="img" aria-label="Eval correctness trend across baseline versions">
        <defs>
          <linearGradient id="adjusted-fill" x1="0" y1="0" x2="0" y2="1">
            <stop offset="0%" stopColor={SERIES.adjusted} stopOpacity="0.32" />
            <stop offset="100%" stopColor={SERIES.adjusted} stopOpacity="0" />
          </linearGradient>
        </defs>
        {gridlines.map((g) => (
          <g key={g}>
            <line
              x1={PAD.left}
              x2={W - PAD.right}
              y1={yFor(g)}
              y2={yFor(g)}
              className={g === GATE_PCT ? 'gate-line' : 'gridline'}
            />
            <text x={PAD.left - 8} y={yFor(g)} className="axis-label y-label">
              {g}
            </text>
          </g>
        ))}
        <text x={W - PAD.right} y={yFor(GATE_PCT) - 6} className="gate-label">
          90% DoD gate
        </text>

        <path d={areaPath} fill="url(#adjusted-fill)" stroke="none" />
        <path d={linePath('raw_pct')} className="trend-line" stroke={SERIES.raw} />
        <path d={linePath('adjusted_pct')} className="trend-line" stroke={SERIES.adjusted} />

        {points.map((p, i) => (
          <g key={p.version}>
            <text x={xFor(i)} y={H - 10} className="axis-label x-label">
              {p.version}
            </text>
            <circle
              cx={xFor(i)}
              cy={yFor(p.raw_pct)}
              r={5}
              fill={SERIES.raw}
              stroke="var(--surface)"
              strokeWidth={2}
            />
            <circle
              cx={xFor(i)}
              cy={yFor(p.adjusted_pct)}
              r={6}
              fill={SERIES.adjusted}
              stroke={STATUS_RING[p.status]}
              strokeWidth={2.5}
            />
            {/* invisible wide hit target, taller than the plotted markers */}
            <rect
              x={xFor(i) - plotW / points.length / 2}
              y={PAD.top}
              width={plotW / points.length}
              height={plotH}
              fill="transparent"
              onMouseEnter={() => setHoverIdx(i)}
              onMouseLeave={() => setHoverIdx((cur) => (cur === i ? null : cur))}
            />
          </g>
        ))}
      </svg>

      {hovered && (
        <div className="trend-tooltip">
          <div className="trend-tooltip-head">
            <strong>{hovered.version}</strong>
            <span className={`status-pill status-${hovered.status}`}>{hovered.status}</span>
            <span className="trend-tooltip-date">{hovered.date}</span>
          </div>
          <div className="trend-tooltip-metrics">
            <span>
              <span className="legend-swatch" style={{ background: SERIES.adjusted }} />
              Adjusted <b className="mono">{hovered.adjusted_pct}%</b>
            </span>
            <span>
              <span className="legend-swatch" style={{ background: SERIES.raw }} />
              Raw <b className="mono">{hovered.raw_pct}%</b>
            </span>
          </div>
          <p className="trend-tooltip-annotation">{hovered.annotation}</p>
        </div>
      )}
    </div>
  )
}
