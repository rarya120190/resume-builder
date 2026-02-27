/**
 * src/components/ResumeUpload.tsx
 *
 * PURPOSE:
 *   Drag-and-drop / click-to-upload component for the master resume.
 *   Calls POST /api/upload/resume, shows a preview of parsed text,
 *   and returns the file_id to the parent via onUploaded callback.
 *
 * PROPS:
 *   onUploaded(fileId: string) — called once upload succeeds
 *   onClear()                  — called when user removes the file
 */

import React, { useCallback, useRef, useState } from 'react'
import { uploadResume } from '@/api/client'

interface Props {
  onUploaded: (fileId: string) => void
  onClear: () => void
}

export const ResumeUpload: React.FC<Props> = ({ onUploaded, onClear }) => {
  const [isDragging, setIsDragging] = useState(false)
  const [isUploading, setIsUploading] = useState(false)
  const [uploadedFile, setUploadedFile] = useState<string | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)
  const inputRef = useRef<HTMLInputElement>(null)

  const handleFile = useCallback(
    async (file: File) => {
      const ext = file.name.split('.').pop()?.toLowerCase()
      if (!['pdf', 'docx'].includes(ext ?? '')) {
        setError('Only PDF and DOCX files are supported.')
        return
      }

      setError(null)
      setIsUploading(true)
      try {
        const res = await uploadResume(file)
        setUploadedFile(file.name)
        setPreview(res.parsed_content_preview)
        onUploaded(res.file_id)
      } catch {
        setError('Upload failed. Please try again.')
      } finally {
        setIsUploading(false)
      }
    },
    [onUploaded]
  )

  const handleDrop = useCallback(
    (e: React.DragEvent) => {
      e.preventDefault()
      setIsDragging(false)
      const file = e.dataTransfer.files[0]
      if (file) handleFile(file)
    },
    [handleFile]
  )

  const handleClear = () => {
    setUploadedFile(null)
    setPreview(null)
    setError(null)
    if (inputRef.current) inputRef.current.value = ''
    onClear()
  }

  return (
    <div className="space-y-2">
      <label className="form-label">
        Master Resume{' '}
        <span className="font-normal text-slate-400">(one-time upload — PDF or DOCX)</span>
      </label>

      {!uploadedFile ? (
        <div
          onDragOver={(e) => { e.preventDefault(); setIsDragging(true) }}
          onDragLeave={() => setIsDragging(false)}
          onDrop={handleDrop}
          onClick={() => inputRef.current?.click()}
          className={`cursor-pointer rounded-xl border-2 border-dashed p-8 text-center transition
            ${isDragging
              ? 'border-brand-500 bg-brand-50'
              : 'border-slate-300 hover:border-brand-400 hover:bg-slate-50'
            }`}
        >
          <div className="flex flex-col items-center gap-2 text-slate-500">
            <svg className="h-8 w-8 text-slate-400" fill="none" viewBox="0 0 24 24" stroke="currentColor">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={1.5}
                d="M12 16.5v-9m0 0l-3.5 3.5M12 7.5l3.5 3.5M4.5 19.5h15a1.5 1.5 0 001.5-1.5V9a1.5 1.5 0 00-1.5-1.5h-5.379a1.5 1.5 0 01-1.06-.44L11.44 5.44A1.5 1.5 0 0010.379 5H4.5A1.5 1.5 0 003 6.5v11.5A1.5 1.5 0 004.5 19.5z" />
            </svg>
            {isUploading
              ? <p className="text-sm font-medium text-brand-600">Uploading & parsing…</p>
              : <>
                  <p className="text-sm font-medium">Drop your resume here or <span className="text-brand-600 underline">browse</span></p>
                  <p className="text-xs text-slate-400">PDF or DOCX · Max 10 MB</p>
                </>
            }
          </div>
          <input
            ref={inputRef}
            type="file"
            accept=".pdf,.docx"
            className="sr-only"
            onChange={(e) => { const f = e.target.files?.[0]; if (f) handleFile(f) }}
          />
        </div>
      ) : (
        <div className="rounded-xl border border-green-200 bg-green-50 p-4">
          <div className="flex items-start justify-between gap-3">
            <div className="min-w-0">
              <div className="flex items-center gap-2">
                <span className="text-sm font-medium text-green-800">✓ {uploadedFile}</span>
              </div>
              {preview && (
                <p className="mt-1.5 text-xs text-slate-500 line-clamp-3">{preview}</p>
              )}
            </div>
            <button
              type="button"
              onClick={handleClear}
              className="shrink-0 text-xs text-slate-400 hover:text-red-500 underline"
            >
              Remove
            </button>
          </div>
        </div>
      )}

      {error && <p className="form-error">{error}</p>}
    </div>
  )
}
