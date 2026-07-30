import { defineConfig, loadEnv } from 'vite'
import react from '@vitejs/plugin-react'

// All backend calls go through /api/* and get rewritten to the bare path on
// the backend port — NOT a per-path proxy list. React Router's client-side
// routes (/ask, /recommend, /tutor, ...) are named after the pages they
// represent, which are the same names as the backend's own route prefixes; a
// bare path-prefix proxy (no /api segment) would intercept the browser's
// page-load GET for a client route and send it to the backend instead (hit
// this live: GET /ask for the SPA route got proxied to the backend's
// POST-only /ask and came back 405). The /api prefix makes API calls
// unambiguous no matter what a future page is named.
export default defineConfig(({ mode }) => {
  // loadEnv (not import.meta.env) because this file runs in Node at config
  // time, not in the browser — reads frontend/.env (see .env.example).
  const env = loadEnv(mode, process.cwd(), '')
  const backend = env.VITE_BACKEND_URL || 'http://localhost:8000'
  const port = Number(env.VITE_DEV_PORT) || 5173

  return {
    plugins: [react()],
    server: {
      port,
      proxy: {
        '/api': {
          target: backend,
          rewrite: (path) => path.replace(/^\/api/, ''),
        },
      },
    },
  }
})
