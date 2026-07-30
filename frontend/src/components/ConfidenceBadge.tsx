import './ConfidenceBadge.css'

type Level = 'High' | 'Medium' | 'Low'

/** Parses the trailing "Confidence: X | Basis: ..." line DBSage's prompt
 * structure (PROJECT.md Section 7, Rule 11) always ends a substantive
 * answer with. Returns null if the answer doesn't have one yet (still
 * streaming) or never will (trivial/conversational reply). */
export function parseConfidence(answer: string): { level: Level; basis: string } | null {
  const match = answer.match(/confidence\s*:?[\s*_|]*\s*(high|medium|low)[\s\S]{0,120}?basis\s*:?\s*([^\n]*)/i)
  if (!match) return null
  const level = (match[1].charAt(0).toUpperCase() + match[1].slice(1).toLowerCase()) as Level
  return { level, basis: match[2].trim() }
}

export default function ConfidenceBadge({ level, basis }: { level: Level; basis?: string }) {
  return (
    <span className={`confidence-badge confidence-${level.toLowerCase()}`} title={basis}>
      <span className="confidence-dot" />
      {level} confidence
    </span>
  )
}
