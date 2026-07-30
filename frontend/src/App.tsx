import { Routes, Route } from 'react-router-dom'
import Layout from './components/Layout'
import Dashboard from './pages/Dashboard'
import Ask from './pages/Ask'
import ComingSoon from './pages/ComingSoon'

export default function App() {
  return (
    <Layout>
      <Routes>
        <Route path="/" element={<Dashboard />} />
        <Route path="/ask" element={<Ask />} />
        <Route
          path="/recommend"
          element={<ComingSoon title="Recommend" note="Rubric-based recommendation flow — next after the Ask page." />}
        />
        <Route
          path="/tutor"
          element={<ComingSoon title="Tutor Sessions" note="Session list + skill-level tracking, backed by GET /tutor/sessions (not yet wired)." />}
        />
        <Route
          path="/sandbox"
          element={<ComingSoon title="Sandbox" note="Launch/monitor practice sessions, backed by GET /sandbox/sessions (not yet wired)." />}
        />
        <Route
          path="/knowledge-base"
          element={<ComingSoon title="Knowledge Base" note="Per-DB chunk counts and versions — GET /knowledge-base/stats is live and verified, page not built yet." />}
        />
        <Route
          path="/eval-reports"
          element={<ComingSoon title="Eval Reports" note="Full baseline history browsing beyond the dashboard's trend chart." />}
        />
        <Route
          path="/settings"
          element={<ComingSoon title="Settings" note="LLM provider toggle, model selection, cache threshold tuning." />}
        />
      </Routes>
    </Layout>
  )
}
