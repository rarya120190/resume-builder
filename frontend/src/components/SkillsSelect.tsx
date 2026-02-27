/**
 * src/components/SkillsSelect.tsx — Multi-select Skills Input
 *
 * PURPOSE:
 *   Thin wrapper around react-select used in ProfileForm.tsx to provide
 *   a searchable, multi-select skills dropdown with free-text entry.
 *
 * USAGE (inside react-hook-form):
 *   <Controller name="skills" control={control}
 *     render={({ field }) => (
 *       <SkillsSelect value={field.value} onChange={field.onChange} />
 *     )} />
 *
 * EXTENDING:
 *   - Replace SKILL_OPTIONS with an API call to /api/skills
 *   - Add `creatable` behaviour to let users type custom skills not in the list
 */

import React from 'react'
import Select from 'react-select'
import type { SelectOption } from '@/types'

interface SkillsSelectProps {
  /** Currently selected skill strings */
  value: string[]
  /** Called with the new array of selected skill strings */
  onChange: (skills: string[]) => void
  /** Optional placeholder text */
  placeholder?: string
}

// Common skills — extend or replace with your own list
const SKILL_OPTIONS: SelectOption[] = [
  'Python', 'JavaScript', 'TypeScript', 'Java', 'C#', 'C++', 'Go', 'Rust',
  'Swift', 'Kotlin', 'Ruby', 'PHP', 'React', 'Vue.js', 'Angular', 'Next.js',
  'Node.js', 'FastAPI', 'Django', 'Flask', 'Spring Boot', 'Express.js',
  'GraphQL', 'REST APIs', 'Machine Learning', 'Deep Learning', 'TensorFlow',
  'PyTorch', 'scikit-learn', 'Pandas', 'NumPy', 'SQL', 'Data Analysis',
  'NLP', 'LLMs', 'OpenAI API', 'AWS', 'Google Cloud', 'Azure', 'Docker',
  'Kubernetes', 'CI/CD', 'GitHub Actions', 'Terraform', 'PostgreSQL', 'MySQL',
  'MongoDB', 'Redis', 'Elasticsearch', 'SQLite', 'Figma', 'Sketch', 'Adobe XD',
  'User Research', 'Wireframing', 'Prototyping', 'Leadership', 'Project Management',
  'Agile / Scrum', 'Communication', 'Team Collaboration', 'Problem Solving',
].map((s) => ({ value: s, label: s }))

export const SkillsSelect: React.FC<SkillsSelectProps> = ({
  value,
  onChange,
  placeholder = 'Search and select skills…',
}) => {
  const selectedOptions = SKILL_OPTIONS.filter((o) => value.includes(o.value))

  const handleChange = (opts: readonly SelectOption[]) => {
    onChange(opts.map((o) => o.value))
  }

  return (
    <Select<SelectOption, true>
      isMulti
      options={SKILL_OPTIONS}
      value={selectedOptions}
      onChange={handleChange}
      placeholder={placeholder}
      classNamePrefix="rs"
      closeMenuOnSelect={false}
      noOptionsMessage={() => 'No matching skills found'}
      styles={{
        // Blend the control into the form-input look
        control: (base, state) => ({
          ...base,
          borderColor: state.isFocused ? '#6366f1' : '#cbd5e1',
          boxShadow: state.isFocused ? '0 0 0 2px rgba(99,102,241,.25)' : 'none',
          borderRadius: '0.5rem',
          padding: '0.125rem',
          '&:hover': { borderColor: '#6366f1' },
        }),
        multiValue: (base) => ({
          ...base,
          backgroundColor: '#e0e7ff',
          borderRadius: '0.375rem',
        }),
        multiValueLabel: (base) => ({
          ...base,
          color: '#4338ca',
          fontWeight: 500,
          fontSize: '0.8125rem',
        }),
        multiValueRemove: (base) => ({
          ...base,
          color: '#6366f1',
          '&:hover': { backgroundColor: '#c7d2fe', color: '#4338ca' },
        }),
      }}
    />
  )
}
