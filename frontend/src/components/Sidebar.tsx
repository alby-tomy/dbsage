import { NavLink } from 'react-router-dom'
import './Sidebar.css'

const NAV_ITEMS = [
  { to: '/', label: 'Dashboard', end: true },
  { to: '/ask', label: 'Ask' },
  { to: '/recommend', label: 'Recommend' },
  { to: '/tutor', label: 'Tutor Sessions' },
  { to: '/sandbox', label: 'Sandbox' },
  { to: '/knowledge-base', label: 'Knowledge Base' },
  { to: '/eval-reports', label: 'Eval Reports' },
  { to: '/settings', label: 'Settings' },
]

export default function Sidebar() {
  return (
    <nav className="sidebar" aria-label="Main navigation">
      <div className="sidebar-brand">
        <span className="sidebar-logo mono">DB</span>
        <span className="sidebar-brand-text">
          <span className="sidebar-brand-mark mono">DBSage</span>
          <span className="sidebar-brand-sub">local &middot; Ollama</span>
        </span>
      </div>
      <ul className="sidebar-nav">
        {NAV_ITEMS.map((item) => (
          <li key={item.to}>
            <NavLink
              to={item.to}
              end={item.end}
              className={({ isActive }) => (isActive ? 'active' : '')}
            >
              {item.label}
            </NavLink>
          </li>
        ))}
      </ul>
    </nav>
  )
}
