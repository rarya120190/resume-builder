# AI Resume & Cover Letter Builder

A full-stack web app that generates tailored resumes and cover letters using GPT-4o.  
You fill in your profile, paste the job description, optionally upload your master resume — and the AI does the rest, producing a downloadable PDF.

---

## ✨ Features

| Feature | Details |
|---|---|
| **10-field profile form** | Name, Email, Phone, LinkedIn, Location, Profession, Sub-Profession, Skills, Job Description, Document Type |
| **Master resume upload** | Drag-and-drop PDF or DOCX; parsed text is fed to the AI for context |
| **Multi-select skills** | Searchable dropdown with 60+ pre-loaded skills |
| **AI generation** | GPT-4o writes a tailored resume and/or cover letter in HTML |
| **PDF export** | WeasyPrint renders professional-quality PDFs (no external binary required) |
| **Live HTML preview** | See the generated document in an iframe before downloading |

---

## 🗂 Project Structure

```
resume-builder/
├── backend/                  # Python FastAPI server
│   ├── app/
│   │   ├── api/              # Route handlers (upload, generate, download)
│   │   ├── models/           # Pydantic request/response models
│   │   ├── services/         # AI (OpenAI) + PDF (WeasyPrint) services
│   │   ├── utils/            # Document parser, in-memory file store
│   │   ├── config.py         # Settings via pydantic-settings
│   │   └── main.py           # FastAPI app factory + CORS
│   ├── requirements.txt
│   └── .env.example          # Copy to .env and fill in your API key
│
└── frontend/                 # React + TypeScript + Vite
    ├── src/
    │   ├── api/client.ts     # Axios API client
    │   ├── components/       # ResumeUpload, ProfileForm, ResultsPanel, SkillsSelect
    │   ├── types/index.ts    # TypeScript types mirroring backend models
    │   ├── App.tsx           # Root component
    │   └── main.tsx          # React DOM entry point
    ├── package.json
    └── vite.config.ts        # Dev server (port 3000) + proxy to backend :8000
```

---

## 🚀 Quick Start

### Prerequisites

| Tool | Version | Install |
|---|---|---|
| Python | 3.11+ | https://python.org |
| Node.js | 18+ (LTS) | https://nodejs.org |
| Git | any | https://git-scm.com |

> **Windows users**: After installing Node.js, open a **new** PowerShell window so `npm` is on the PATH.

---

### 1 — Backend Setup

```powershell
cd backend

# Install Python dependencies
pip install -r requirements.txt

# Create your .env file
copy .env.example .env
```

Open `.env` and set your OpenAI API key:

```env
OPENAI_API_KEY=sk-...your-key-here...
```

Start the API server:

```powershell
uvicorn app.main:app --reload --port 8000
```

The API is now running at **http://localhost:8000**  
Interactive docs: **http://localhost:8000/docs**

---

### 2 — Frontend Setup

```powershell
cd frontend

# Install npm packages
npm install

# Start the dev server
npm run dev
```

The UI is now running at **http://localhost:3000**

> Vite automatically proxies all `/api/*` requests to the backend on port 8000, so no CORS configuration is needed during development.

---

## ⚙️ Environment Variables

All variables live in `backend/.env`.  Copy `backend/.env.example` to get started.

| Variable | Required | Default | Description |
|---|---|---|---|
| `OPENAI_API_KEY` | **Yes** | — | Your OpenAI secret key |
| `OPENAI_MODEL` | No | `gpt-4o` | Any chat model (e.g. `gpt-4o-mini` for lower cost) |
| `DATABASE_URL` | No | `sqlite+aiosqlite:///./resume_builder.db` | Production: use a PostgreSQL URL |
| `UPLOAD_DIR` | No | `uploads` | Temp directory for uploaded resumes |
| `OUTPUT_DIR` | No | `outputs` | Directory for generated PDFs |
| `ALLOWED_ORIGINS` | No | `http://localhost:3000` | Comma-separated CORS origins |
| `DEBUG` | No | `false` | Set `true` to enable verbose logging |

---

## 🔌 API Reference

### `POST /api/upload/resume`
Upload a master resume (PDF or DOCX, max 10 MB).

**Returns** `{ file_id, filename, parsed_content_preview }`

---

### `POST /api/generate`
Generate resume and/or cover letter.

**Body** (all fields from the form):
```json
{
  "full_name": "Jane Doe",
  "email": "jane@example.com",
  "phone_number": "+1 555-867-5309",
  "linkedin_url": "https://linkedin.com/in/janedoe",
  "location": "San Francisco, CA",
  "profession": "Software Engineer",
  "sub_profession": "Frontend Engineer",
  "skills": ["React", "TypeScript", "Node.js"],
  "job_description": "We are looking for...",
  "document_type": "both",
  "master_resume_file_id": "uuid-from-upload-endpoint"
}
```

**Returns** `{ session_id, documents: [{ document_type, content_html, download_url, filename }] }`

---

### `GET /api/download/{filename}`
Download a generated PDF by filename.

---

## 🛠 Production Deployment

### Backend (e.g. Railway, Render, Fly.io)

1. Set all env vars in the hosting dashboard
2. Change `DATABASE_URL` to a PostgreSQL connection string
3. Start command: `uvicorn app.main:app --host 0.0.0.0 --port $PORT`

### Frontend (e.g. Vercel, Netlify)

1. `npm run build` — outputs to `frontend/dist/`
2. Set the base URL in `src/api/client.ts` to your production API URL
   ```ts
   const BASE_URL = 'https://your-api.example.com/api'
   ```
3. Deploy `frontend/dist/` as a static site

---

## 💡 Customization Tips

- **Change the AI model**: Set `OPENAI_MODEL=gpt-4o-mini` in `.env` for faster + cheaper generation
- **Change PDF styling**: Edit `BASE_CSS` in `backend/app/services/pdf_service.py`
- **Add more professions**: Extend the `Profession` enum in `backend/app/models/user_profile.py` and the `PROFESSIONS` array in `frontend/src/types/index.ts`
- **Add more skills**: Extend `SKILL_OPTIONS` in `frontend/src/components/SkillsSelect.tsx`
- **Persist uploaded files**: Replace the in-memory `FileStore` in `backend/app/utils/file_store.py` with Redis or a database table

---

## 📋 Tech Stack

| Layer | Technology |
|---|---|
| Backend framework | FastAPI 0.110 |
| AI | OpenAI GPT-4o via `openai` SDK |
| PDF generation | WeasyPrint 61 |
| Resume parsing | PyMuPDF (PDF) + python-docx (DOCX) |
| Data validation | Pydantic v2 + pydantic-settings |
| Frontend framework | React 18 + TypeScript |
| Build tool | Vite 5 |
| Styling | Tailwind CSS 3 |
| Form management | react-hook-form + Zod |
| HTTP client | axios |
| Multi-select UI | react-select |
