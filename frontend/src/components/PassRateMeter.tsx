import type { BaselineEntry } from '../lib/api'
import './PassRateMeter.css'

// A single ratio against a limit (pass rate) — built as a progress ring/meter
// rather than a 2-slice pie/donut per the dataviz skill's anti-pattern rule
// ("A one-bar bar chart, or a 2-slice pie" -> "A stat tile / meter, the
// number is the chart"). Counts are derived from the current canonical
// baseline's real on_kb_entries + adjusted_pct — not fabricated.
const R = 72
const STROKE = 14
const C = 2 * Math.PI * R

export default function PassRateMeter({ baseline }: { baseline: BaselineEntry | null }) {
  if (!baseline) {
    return (
      <div className="pass-meter card">
        <h3>Eval pass rate</h3>
        <p className="state-note">No canonical baseline recorded yet.</p>
      </div>
    )
  }

  const pct = baseline.adjusted_pct
  const passed = Math.round((pct / 100) * baseline.on_kb_entries)
  const failed = baseline.on_kb_entries - passed
  const dash = (Math.max(0, Math.min(100, pct)) / 100) * C

  return (
    <div className="pass-meter card">
      <div className="pass-meter-head">
        <h3>Eval pass rate</h3>
        <p>
          {baseline.version} &middot; {baseline.on_kb_entries} in-KB entries
        </p>
      </div>

      <div className="pass-meter-ring">
        <svg width={2 * (R + STROKE)} height={2 * (R + STROKE)} viewBox={`0 0 ${2 * (R + STROKE)} ${2 * (R + STROKE)}`}>
          <circle
            cx={R + STROKE}
            cy={R + STROKE}
            r={R}
            fill="none"
            stroke="var(--surface-3)"
            strokeWidth={STROKE}
          />
          <circle
            cx={R + STROKE}
            cy={R + STROKE}
            r={R}
            fill="none"
            stroke="var(--good)"
            strokeWidth={STROKE}
            strokeLinecap="round"
            strokeDasharray={`${dash} ${C - dash}`}
            transform={`rotate(-90 ${R + STROKE} ${R + STROKE})`}
          />
        </svg>
        <div className="pass-meter-center">
          <span className="pass-meter-pct mono">{pct}%</span>
          <span className="pass-meter-sub">adjusted</span>
        </div>
      </div>

      <div className="pass-meter-legend">
        <span>
          <span className="legend-swatch" style={{ background: 'var(--good)' }} />
          Passed <b className="mono">{passed}</b>
        </span>
        <span>
          <span className="legend-swatch" style={{ background: 'var(--surface-3)' }} />
          Failed <b className="mono">{failed}</b>
        </span>
      </div>
    </div>
  )
}
