import { useState } from 'react'
import './SourceChips.css'

export interface Source {
  id: string
  source: string
  heading: string
  distance: number | null
}

export default function SourceChips({ sources }: { sources: Source[] }) {
  const [openId, setOpenId] = useState<string | null>(null)
  if (sources.length === 0) return null

  return (
    <div className="source-chips">
      {sources.map((s) => {
        const open = openId === s.id
        return (
          <div key={s.id} className={`source-chip ${open ? 'open' : ''}`}>
            <button
              type="button"
              onClick={() => setOpenId(open ? null : s.id)}
              aria-expanded={open}
            >
              <span className="source-chip-doc mono">{s.source}</span>
              {s.distance !== null && (
                <span className="source-chip-dist mono">{s.distance.toFixed(2)}</span>
              )}
            </button>
            {open && (
              <div className="source-chip-detail">
                <div>
                  <span className="label">Section</span> {s.heading}
                </div>
                <div>
                  <span className="label">Chunk ID</span>{' '}
                  <span className="mono">{s.id}</span>
                </div>
                {s.distance !== null && (
                  <div>
                    <span className="label">Cosine distance</span>{' '}
                    <span className="mono">{s.distance.toFixed(4)}</span>
                  </div>
                )}
              </div>
            )}
          </div>
        )
      })}
    </div>
  )
}
