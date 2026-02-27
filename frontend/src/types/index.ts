// src/types/index.ts
// ─────────────────────────────────────────────────────────────
// Shared TypeScript types that mirror the backend Pydantic models.
// Keep these in sync with backend/app/models/user_profile.py
// ─────────────────────────────────────────────────────────────

export const PROFESSIONS = [
  'Software Engineering',
  'Data Science',
  'Product Management',
  'Design / UX',
  'Marketing',
  'Finance',
  'Sales',
  'Operations',
  'Healthcare',
  'Education',
  'Legal',
  'Other',
] as const

export type Profession = (typeof PROFESSIONS)[number]

export type DocumentType = 'resume' | 'cover_letter' | 'both'

// The form data shape — maps 1:1 to UserProfileRequest on backend
export interface ProfileFormData {
  full_name: string
  email: string
  phone_number: string
  linkedin_url: string
  location?: string          // optional
  profession: Profession
  sub_profession?: string    // optional
  skills: string[]           // multi-select
  job_description: string
  document_type: DocumentType
  master_resume_file_id?: string  // set after upload
}

// API response types
export interface GeneratedDocument {
  document_type: DocumentType
  content_html: string
  download_url: string
  filename: string
}

export interface GenerationResponse {
  success: boolean
  message: string
  documents: GeneratedDocument[]
  session_id: string
}

export interface UploadResponse {
  success: boolean
  message: string
  file_id: string
  filename: string
  parsed_content_preview: string
}

export interface ApiError {
  success: false
  error: string
  detail?: string
}

// react-select option shape
export interface SelectOption {
  value: string
  label: string
}
