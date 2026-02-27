/**
 * src/App.tsx — Root Application Component
 *
 * PURPOSE:
 *   Single-page shell that:
 *     1. Renders the <ProfileForm /> (main form + upload + generate)
 *     2. Provides the global <Toaster /> so any component can call toast()
 *     3. Shows a minimal nav/footer with branding
 *
 * EXTENDING:
 *   - Add React Router here for multi-page flows (history, saved sessions, etc.)
 *   - Wrap with a <ThemeProvider /> if you add dark-mode support
 */

import React from 'react'
import { Toaster } from 'react-hot-toast'
import { ProfileForm } from './components/ProfileForm'

const App: React.FC = () => {
  return (
    <div className="min-h-screen bg-gradient-to-br from-slate-50 to-indigo-50">
      {/* ── Top nav bar ── */}
      <nav className="sticky top-0 z-10 bg-white/80 backdrop-blur border-b border-slate-200 shadow-sm">
        <div className="mx-auto max-w-3xl px-4 py-3 flex items-center gap-3">
          {/* Brand mark */}
          <div className="h-8 w-8 rounded-lg bg-brand-600 flex items-center justify-center text-white font-bold text-sm select-none">
            AI
          </div>
          <span className="font-semibold text-slate-800 tracking-tight">
            Resume &amp; Cover Letter Builder
          </span>
          <span className="ml-auto text-xs text-slate-400">Powered by GPT-4o</span>
        </div>
      </nav>

      {/* ── Main content ── */}
      <main>
        <ProfileForm />
      </main>

      {/* ── Footer ── */}
      <footer className="text-center py-6 text-xs text-slate-400 border-t border-slate-200 mt-12">
        Built with FastAPI + React + OpenAI · Documents are generated fresh every time and not stored.
      </footer>

      {/* ── Global toast notifications ── */}
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 4000,
          style: { borderRadius: '0.75rem', fontSize: '0.875rem' },
          success: { iconTheme: { primary: '#6366f1', secondary: '#fff' } },
          error:   { iconTheme: { primary: '#ef4444', secondary: '#fff' } },
        }}
      />
    </div>
  )
}

export default App
