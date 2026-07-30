import type { ReactNode } from 'react'
import './StatCard.css'

export default function StatCard({
  label,
  value,
  sub,
  tone,
  icon,
  iconTone,
}: {
  label: string
  value: ReactNode
  sub?: ReactNode
  tone?: 'good' | 'warn' | 'critical'
  icon?: ReactNode
  iconTone?: 'accent' | 'accent-2' | 'good' | 'warn' | 'critical'
}) {
  return (
    <div className="stat-card card">
      <div className="stat-card-top">
        <span className="stat-label">{label}</span>
        {icon && <span className={`stat-icon-tile tone-${iconTone ?? tone ?? 'accent'}`}>{icon}</span>}
      </div>
      <span className={`stat-value mono ${tone ? `tone-${tone}` : ''}`}>{value}</span>
      {sub && <span className="stat-sub">{sub}</span>}
    </div>
  )
}
