/**
 * src/components/ProfileForm.tsx — Main 10-Field Input Form
 *
 * PURPOSE:
 *   Full form with all 10 required fields:
 *     1. Full Name
 *     2. Email
 *     3. Phone Number
 *     4. LinkedIn URL
 *     5. Job Description
 *     6. Master Resume Upload (one-time)
 *     7. Profession (dropdown)
 *     8. Sub Profession (optional text)
 *     9. Location (optional)
 *    10. Skills (multi-select)
 *
 *   Validates with Zod, submits to backend, shows generated documents.
 *
 * EXTENDING:
 *   - Add new fields to the `schema` object and the JSX below
 *   - Skills list can be pulled from the backend via a /api/skills endpoint
 */

import React, { useState } from 'react'
import { useForm, Controller } from 'react-hook-form'
import { zodResolver } from '@hookform/resolvers/zod'
import { z } from 'zod'
import Select from 'react-select'
import toast from 'react-hot-toast'
import { generateDocuments } from '@/api/client'
import { PROFESSIONS } from '@/types'
import type { GeneratedDocument, ProfileFormData, SelectOption } from '@/types'
import { ResumeUpload } from './ResumeUpload'
import { ResultsPanel } from './ResultsPanel'

// ── Validation Schema ────────────────────────────────────────────────
const schema = z.object({
  full_name:       z.string().min(2, 'Name must be at least 2 characters'),
  email:           z.string().email('Enter a valid email address'),
  phone_number:    z.string().min(7, 'Enter a valid phone number'),
  linkedin_url:    z.string().url('Enter a valid URL').refine(
                     (v) => v.includes('linkedin.com'),
                     'Must be a LinkedIn profile URL'
                   ),
  location:        z.string().max(100).optional().or(z.literal('')),
  profession:      z.string().min(1, 'Select a profession'),
  sub_profession:  z.string().max(100).optional().or(z.literal('')),
  skills:          z.array(z.string()).min(1, 'Add at least one skill'),
  job_description: z.string().min(50, 'Paste the full job description (min 50 characters)'),
  document_type:   z.enum(['resume', 'cover_letter', 'both']),
})

type FormValues = z.infer<typeof schema>

// ── Skills options — extend this list as needed ─────────────────────
const SKILL_OPTIONS: SelectOption[] = [
  // Programming Languages
  'Python', 'JavaScript', 'TypeScript', 'Java', 'C#', 'C++', 'Go', 'Rust', 'Swift', 'Kotlin', 'Ruby', 'PHP',
  // Frontend
  'React', 'Vue.js', 'Angular', 'Next.js', 'HTML/CSS', 'Tailwind CSS', 'Sass',
  // Backend
  'Node.js', 'FastAPI', 'Django', 'Flask', 'Spring Boot', 'Express.js', 'GraphQL', 'REST APIs',
  // Data & AI
  'Machine Learning', 'Deep Learning', 'TensorFlow', 'PyTorch', 'scikit-learn',
  'Pandas', 'NumPy', 'SQL', 'Data Analysis', 'NLP', 'LLMs', 'OpenAI API',
  // Cloud & DevOps
  'AWS', 'Google Cloud', 'Azure', 'Docker', 'Kubernetes', 'CI/CD', 'GitHub Actions', 'Terraform',
  // Databases
  'PostgreSQL', 'MySQL', 'MongoDB', 'Redis', 'Elasticsearch', 'SQLite',
  // Design
  'Figma', 'Sketch', 'Adobe XD', 'User Research', 'Wireframing', 'Prototyping',
  // Soft skills
  'Leadership', 'Project Management', 'Agile / Scrum', 'Communication',
  'Team Collaboration', 'Problem Solving', 'Critical Thinking',
].map((s) => ({ value: s, label: s }))

const PROFESSION_OPTIONS = PROFESSIONS.map((p) => ({ value: p, label: p }))

// ── Component ────────────────────────────────────────────────────────
export const ProfileForm: React.FC = () => {
  const [masterFileId, setMasterFileId] = useState<string | undefined>()
  const [isGenerating, setIsGenerating] = useState(false)
  const [results, setResults] = useState<GeneratedDocument[] | null>(null)

  const {
    register,
    handleSubmit,
    control,
    formState: { errors },
  } = useForm<FormValues>({
    resolver: zodResolver(schema),
    defaultValues: { document_type: 'both', skills: [] },
  })

  const onSubmit = async (values: FormValues) => {
    setIsGenerating(true)
    setResults(null)

    const payload: ProfileFormData = {
      ...values,
      location: values.location || undefined,
      sub_profession: values.sub_profession || undefined,
      master_resume_file_id: masterFileId,
    }

    try {
      const res = await generateDocuments(payload)
      setResults(res.documents)
      toast.success('Documents generated successfully!')
    } catch (err: unknown) {
      const message =
        (err as { response?: { data?: { detail?: string } } })?.response?.data?.detail ||
        'Generation failed. Please check your API key and try again.'
      toast.error(message)
    } finally {
      setIsGenerating(false)
    }
  }

  return (
    <div className="mx-auto max-w-3xl px-4 py-10 space-y-8">
      {/* ── Header ── */}
      <header className="text-center space-y-2">
        <h1 className="text-3xl font-bold text-slate-900">
          AI Resume & Cover Letter Builder
        </h1>
        <p className="text-slate-500 text-sm">
          Fill in your details, paste the job description, and let AI do the heavy lifting.
        </p>
      </header>

      <form onSubmit={handleSubmit(onSubmit)} className="space-y-6">

        {/* ── Card 1: Personal Info ── */}
        <section className="card space-y-4">
          <h2 className="font-semibold text-slate-800">Personal Information</h2>

          {/* 1. Full Name */}
          <div>
            <label className="form-label">Full Name *</label>
            <input {...register('full_name')} className="form-input" placeholder="Jane Doe" />
            {errors.full_name && <p className="form-error">{errors.full_name.message}</p>}
          </div>

          {/* 2. Email */}
          <div>
            <label className="form-label">Email Address *</label>
            <input {...register('email')} type="email" className="form-input" placeholder="jane@email.com" />
            {errors.email && <p className="form-error">{errors.email.message}</p>}
          </div>

          {/* 3. Phone */}
          <div>
            <label className="form-label">Phone Number *</label>
            <input {...register('phone_number')} className="form-input" placeholder="+1 (555) 867-5309" />
            {errors.phone_number && <p className="form-error">{errors.phone_number.message}</p>}
          </div>

          {/* 4. LinkedIn */}
          <div>
            <label className="form-label">LinkedIn Profile URL *</label>
            <input {...register('linkedin_url')} className="form-input" placeholder="https://linkedin.com/in/janedoe" />
            {errors.linkedin_url && <p className="form-error">{errors.linkedin_url.message}</p>}
          </div>

          {/* 9. Location (optional) */}
          <div>
            <label className="form-label">
              Location{' '}
              <span className="font-normal text-slate-400">(optional)</span>
            </label>
            <input {...register('location')} className="form-input" placeholder="San Francisco, CA" />
            {errors.location && <p className="form-error">{errors.location.message}</p>}
          </div>
        </section>

        {/* ── Card 2: Professional Info ── */}
        <section className="card space-y-4">
          <h2 className="font-semibold text-slate-800">Professional Profile</h2>

          {/* 7. Profession */}
          <div>
            <label className="form-label">Profession *</label>
            <Controller
              name="profession"
              control={control}
              render={({ field }) => (
                <Select
                  options={PROFESSION_OPTIONS}
                  value={PROFESSION_OPTIONS.find((o) => o.value === field.value) ?? null}
                  onChange={(opt) => field.onChange(opt?.value ?? '')}
                  placeholder="Select your profession…"
                  classNamePrefix="rs"
                />
              )}
            />
            {errors.profession && <p className="form-error">{errors.profession.message}</p>}
          </div>

          {/* 8. Sub Profession (optional) */}
          <div>
            <label className="form-label">
              Sub Profession{' '}
              <span className="font-normal text-slate-400">(optional)</span>
            </label>
            <input
              {...register('sub_profession')}
              className="form-input"
              placeholder="e.g. Machine Learning Engineer, Frontend Developer"
            />
          </div>

          {/* 10. Skills (multi-select) */}
          <div>
            <label className="form-label">Skills * <span className="font-normal text-slate-400">(select all that apply)</span></label>
            <Controller
              name="skills"
              control={control}
              render={({ field }) => (
                <Select
                  isMulti
                  options={SKILL_OPTIONS}
                  value={SKILL_OPTIONS.filter((o) => field.value.includes(o.value))}
                  onChange={(opts) => field.onChange(opts.map((o) => o.value))}
                  placeholder="Search and select skills…"
                  classNamePrefix="rs"
                  closeMenuOnSelect={false}
                />
              )}
            />
            {errors.skills && <p className="form-error">{errors.skills.message}</p>}
          </div>
        </section>

        {/* ── Card 3: Resume Upload ── */}
        <section className="card">
          {/* 6. Master Resume Upload */}
          <ResumeUpload
            onUploaded={(id) => setMasterFileId(id)}
            onClear={() => setMasterFileId(undefined)}
          />
        </section>

        {/* ── Card 4: Job Description ── */}
        <section className="card space-y-4">
          <h2 className="font-semibold text-slate-800">Job Application</h2>

          {/* 5. Job Description */}
          <div>
            <label className="form-label">Job Description *</label>
            <textarea
              {...register('job_description')}
              rows={8}
              className="form-input resize-y"
              placeholder="Paste the full job description here…"
            />
            {errors.job_description && (
              <p className="form-error">{errors.job_description.message}</p>
            )}
          </div>

          {/* Document type selection */}
          <div>
            <label className="form-label">What would you like to generate?</label>
            <div className="flex gap-3 flex-wrap">
              {([
                { value: 'both',         label: '✦ Both'         },
                { value: 'resume',       label: '📄 Resume Only' },
                { value: 'cover_letter', label: '✉️ Cover Letter Only' },
              ] as const).map(({ value, label }) => (
                <label key={value} className="flex items-center gap-2 cursor-pointer">
                  <input type="radio" value={value} {...register('document_type')} className="accent-brand-600" />
                  <span className="text-sm text-slate-700">{label}</span>
                </label>
              ))}
            </div>
          </div>
        </section>

        {/* ── Submit ── */}
        <button type="submit" disabled={isGenerating} className="btn-primary w-full py-4 text-base">
          {isGenerating
            ? <>
                <svg className="h-4 w-4 animate-spin" viewBox="0 0 24 24" fill="none">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4" />
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8v8H4z" />
                </svg>
                Generating… (this may take 30–60s)
              </>
            : '✦ Generate My Documents'
          }
        </button>
      </form>

      {/* ── Results Panel ── */}
      {results && <ResultsPanel documents={results} />}
    </div>
  )
}
