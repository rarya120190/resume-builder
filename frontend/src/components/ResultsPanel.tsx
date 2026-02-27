/**
 * src/components/ResultsPanel.tsx — Generated Document Results View
 *
 * PURPOSE:
 *   Displays the AI-generated resume and/or cover letter after a successful
 *   /api/generate call. Shows an HTML preview inline and provides a PDF
 *   download button for each document.
 *
 * USAGE:
 *   <ResultsPanel documents={generationResponse.documents} />
 *
 * EXTENDING:
 *   - Add a "Copy to clipboard" button on each document
 *   - Add an "Edit in rich-text editor" mode
 *   - Wire in a "Regenerate" button that re-submits the same payload
 */

import React, { useState } from 'react'
import { getDownloadUrl } from '@/api/client'
import type { GeneratedDocument } from '@/types'

interface ResultsPanelProps {
  documents: GeneratedDocument[]
}

const DOC_LABELS: Record<string, string> = {
  resume:       '📄 Resume',
  cover_letter: '✉️  Cover Letter',
}

export const ResultsPanel: React.FC<ResultsPanelProps> = ({ documents }) => {
  // Track which document tab is currently previewed
  const [activeIdx, setActiveIdx] = useState(0)
  const active = documents[activeIdx]

  return (
    <section className="card space-y-4">
      <div className="flex items-center justify-between flex-wrap gap-2">
        <h2 className="font-semibold text-slate-800 text-lg">Your Generated Documents</h2>
        <span className="text-xs text-slate-400">
          Review below, then download as PDF
        </span>
      </div>

      {/* ── Tab bar (only shown when both docs are present) ── */}
      {documents.length > 1 && (
        <div className="flex gap-2">
          {documents.map((doc, i) => (
            <button
              key={doc.document_type}
              type="button"
              onClick={() => setActiveIdx(i)}
              className={`px-4 py-1.5 rounded-full text-sm font-medium transition-colors ${
                i === activeIdx
                  ? 'bg-brand-600 text-white'
                  : 'bg-slate-100 text-slate-600 hover:bg-slate-200'
              }`}
            >
              {DOC_LABELS[doc.document_type] ?? doc.document_type}
            </button>
          ))}
        </div>
      )}

      {/* ── HTML Preview ── */}
      {active && (
        <div className="rounded-xl border border-slate-200 bg-white overflow-hidden">
          {/* Label strip */}
          <div className="flex items-center justify-between px-4 py-2 bg-slate-50 border-b border-slate-200">
            <span className="text-sm font-medium text-slate-600">
              {DOC_LABELS[active.document_type] ?? active.document_type} Preview
            </span>

            {/* Download button */}
            <a
              href={getDownloadUrl(active.filename)}
              download={active.filename}
              className="btn-primary py-1.5 px-4 text-sm inline-flex items-center gap-2"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 24 24"
                fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              Download PDF
            </a>
          </div>

          {/* Sandboxed iframe for the HTML content */}
          <iframe
            title={`${active.document_type} preview`}
            srcDoc={active.content_html}
            sandbox="allow-same-origin"
            className="w-full border-none"
            style={{ height: '70vh', minHeight: '500px' }}
          />
        </div>
      )}

      {/* ── All downloads listed (when multiple docs) ── */}
      {documents.length > 1 && (
        <div className="flex flex-wrap gap-3">
          {documents.map((doc) => (
            <a
              key={doc.document_type}
              href={getDownloadUrl(doc.filename)}
              download={doc.filename}
              className="btn-secondary inline-flex items-center gap-2 text-sm"
            >
              <svg xmlns="http://www.w3.org/2000/svg" className="h-4 w-4" viewBox="0 0 24 24"
                fill="none" stroke="currentColor" strokeWidth="2" strokeLinecap="round" strokeLinejoin="round">
                <path d="M21 15v4a2 2 0 0 1-2 2H5a2 2 0 0 1-2-2v-4" />
                <polyline points="7 10 12 15 17 10" />
                <line x1="12" y1="15" x2="12" y2="3" />
              </svg>
              {DOC_LABELS[doc.document_type] ?? doc.document_type} PDF
            </a>
          ))}
        </div>
      )}
    </section>
  )
}
