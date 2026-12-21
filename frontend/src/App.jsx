import { useEffect, useState } from 'react'
import api from './services/api'

/**
 * Phase 1 scaffold: proves the full frontend -> proxy -> backend -> database
 * chain is live. Phase 10 replaces this with the routed SOC dashboard
 * (/dashboard, /alerts, /incidents, ...).
 */
export default function App() {
  const [health, setHealth] = useState(null)
  const [db, setDb] = useState(null)
  const [error, setError] = useState(null)

  useEffect(() => {
    let mounted = true
    const load = async () => {
      try {
        const [h, d] = await Promise.all([
          api.get('/health'),
          api.get('/health/db'),
        ])
        if (!mounted) return
        setHealth(h.data)
        setDb(d.data)
        setError(null)
      } catch (err) {
        if (mounted) setError(err.message)
      }
    }
    load()
    const timer = setInterval(load, 10000)
    return () => {
      mounted = false
      clearInterval(timer)
    }
  }, [])

  const ok = health?.status === 'ok' && db?.status === 'healthy'

  return (
    <div className="min-h-screen bg-slate-950 text-slate-100">
      {/* Top bar */}
      <header className="border-b border-soc-border bg-soc-panel">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <div className="flex items-center gap-3">
            <span className="text-2xl">🛡️</span>
            <div>
              <h1 className="text-lg font-semibold tracking-tight">
                CTI SOC Platform
              </h1>
              <p className="text-xs text-slate-400">
                AI-Driven Cyber Threat Intelligence · Phase 1 scaffold
              </p>
            </div>
          </div>
          <span
            className={`rounded-full px-3 py-1 text-xs font-medium ${
              ok
                ? 'bg-emerald-500/15 text-emerald-400'
                : 'bg-rose-500/15 text-rose-400'
            }`}
          >
            {ok ? '● SYSTEM HEALTHY' : '● SYSTEM DEGRADED'}
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-10">
        <div className="grid gap-6 md:grid-cols-3">
          {/* API card */}
          <section className="rounded-lg border border-soc-border bg-soc-panel p-5">
            <h2 className="text-sm font-medium text-slate-400">API SERVICE</h2>
            <p className="mt-3 text-2xl font-semibold">
              {health ? 'Online' : error ? 'Offline' : 'Connecting…'}
            </p>
            <dl className="mt-4 space-y-1 text-sm text-slate-400">
              <div className="flex justify-between">
                <dt>Version</dt>
                <dd className="text-slate-200">{health?.version ?? '—'}</dd>
              </div>
              <div className="flex justify-between">
                <dt>Environment</dt>
                <dd className="text-slate-200">{health?.environment ?? '—'}</dd>
              </div>
            </dl>
          </section>

          {/* Database card */}
          <section className="rounded-lg border border-soc-border bg-soc-panel p-5">
            <h2 className="text-sm font-medium text-slate-400">DATABASE</h2>
            <p className="mt-3 text-2xl font-semibold">
              {db?.status === 'healthy'
                ? 'Connected'
                : db
                  ? 'Unavailable'
                  : 'Checking…'}
            </p>
            <dl className="mt-4 space-y-1 text-sm text-slate-400">
              <div className="flex justify-between">
                <dt>Driver</dt>
                <dd className="text-slate-200">{db?.database ?? '—'}</dd>
              </div>
              <div className="flex justify-between">
                <dt>Latency</dt>
                <dd className="text-slate-200">
                  {db ? `${db.latency_ms} ms` : '—'}
                </dd>
              </div>
            </dl>
          </section>

          {/* Status card */}
          <section className="rounded-lg border border-soc-border bg-soc-panel p-5">
            <h2 className="text-sm font-medium text-slate-400">PIPELINE</h2>
            <p className="mt-3 text-2xl font-semibold text-cyan-400">
              Phase 1
            </p>
            <p className="mt-4 text-sm leading-relaxed text-slate-400">
              Architecture, schema, Docker, and config are in place. Detection,
              SHAP, CTI, SOAR, and cloud modules arrive in Phases 2–13.
            </p>
          </section>
        </div>

        {error && (
          <p className="mt-6 rounded border border-rose-500/30 bg-rose-500/10 px-4 py-3 text-sm text-rose-300">
            Backend unreachable: {error}
          </p>
        )}

        <p className="mt-10 text-center text-xs text-slate-600">
          REST docs at <span className="text-slate-400">/docs</span> ·
          WebSocket at <span className="text-slate-400">/api/v1/ws</span>
        </p>
      </main>
    </div>
  )
}
