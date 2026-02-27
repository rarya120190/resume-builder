/**
 * src/api/client.ts — Axios API Client
 *
 * PURPOSE:
 *   Single axios instance with base URL pre-configured.
 *   All API calls go through this client so the base URL is
 *   set in one place. In development the Vite proxy forwards
 *   /api/* to localhost:8000.
 *
 * HOW TO USE:
 *   import { uploadResume, generateDocuments } from '@/api/client'
 */

import axios from 'axios'
import type {
  GenerationResponse,
  ProfileFormData,
  UploadResponse,
} from '@/types'

const api = axios.create({
  baseURL: '/api',
  timeout: 120_000, // 2 min — AI generation can take time
})

// ── Upload master resume ─────────────────────────────────────
export async function uploadResume(file: File): Promise<UploadResponse> {
  const form = new FormData()
  form.append('file', file)
  const { data } = await api.post<UploadResponse>('/upload/resume', form, {
    headers: { 'Content-Type': 'multipart/form-data' },
  })
  return data
}

// ── Generate resume / cover letter ──────────────────────────
export async function generateDocuments(
  profile: ProfileFormData
): Promise<GenerationResponse> {
  const { data } = await api.post<GenerationResponse>('/generate', profile)
  return data
}

// ── Download URL helper ──────────────────────────────────────
export function getDownloadUrl(filename: string): string {
  return `/api/download/${filename}`
}
