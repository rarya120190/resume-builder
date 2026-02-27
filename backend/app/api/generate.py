"""
app/api/generate.py - Resume & Cover Letter Generation Endpoint

PURPOSE:
    Core generation endpoint. Accepts user profile data (and optional file_id
    from an uploaded master resume), calls AIService to generate HTML content,
    renders PDFs via PDFService, and returns download URLs.

ENDPOINT:
    POST /api/generate
    Content-Type: application/json

REQUEST BODY (UserProfileRequest):
    {
        "full_name": "Jane Doe",
        "email": "jane@email.com",
        "phone_number": "+1 555 867 5309",
        "linkedin_url": "https://linkedin.com/in/janedoe",
        "location": "San Francisco, CA",          // optional
        "profession": "Software Engineering",
        "sub_profession": "Frontend Developer",   // optional
        "skills": ["React", "TypeScript", "Python"],
        "job_description": "We are looking for...",
        "document_type": "both",
        "master_resume_file_id": "uuid-from-upload" // optional
    }

RESPONSE:
    {
        "success": true,
        "documents": [
            { "document_type": "resume", "download_url": "/api/download/...", ... },
            { "document_type": "cover_letter", "download_url": "/api/download/...", ... }
        ],
        "session_id": "uuid"
    }
"""

from __future__ import annotations

import uuid
from typing import Optional

from fastapi import APIRouter, HTTPException, Query, status
from pydantic import BaseModel

from app.models.user_profile import (
    DocumentType,
    ErrorResponse,
    GeneratedDocument,
    GenerationResponse,
    UserProfileRequest,
)
from app.services.ai_service import ai_service
from app.services.pdf_service import pdf_service
from app.utils.file_store import file_store

router = APIRouter(prefix="/generate", tags=["Generate"])


class GenerateRequest(UserProfileRequest):
    """
    Extends UserProfileRequest with the optional master resume file_id.
    The file_id is obtained from the /upload/resume endpoint.
    """
    master_resume_file_id: Optional[str] = None


@router.post(
    "",
    response_model=GenerationResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Generate resume and/or cover letter",
    description=(
        "Send user profile data to generate a tailored resume and/or cover letter. "
        "Optionally include a `master_resume_file_id` from a prior upload to ground "
        "the AI in the user's real experience."
    ),
)
async def generate_documents(body: GenerateRequest) -> GenerationResponse:
    """
    Main generation endpoint: AI → HTML → PDF → download URLs.
    """
    session_id = str(uuid.uuid4())

    # ── Retrieve master resume text if provided ────────────────────
    master_text: str | None = None
    if body.master_resume_file_id:
        master_text = file_store.get(body.master_resume_file_id)
        if master_text is None:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=(
                    f"master_resume_file_id '{body.master_resume_file_id}' not found. "
                    "Please upload your master resume first via POST /api/upload/resume."
                ),
            )

    # ── Generate HTML via AI ───────────────────────────────────────
    try:
        generated: dict[str, str] = await ai_service.generate(body, master_text)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"AI generation failed: {exc}",
        ) from exc

    # ── Render PDFs ────────────────────────────────────────────────
    documents: list[GeneratedDocument] = []

    for html_key, doc_type in [
        ("resume_html", DocumentType.RESUME),
        ("cover_letter_html", DocumentType.COVER_LETTER),
    ]:
        if html_key not in generated:
            continue
        try:
            _, filename = pdf_service.render(generated[html_key], doc_type)
            documents.append(
                GeneratedDocument(
                    document_type=doc_type,
                    content_html=generated[html_key],
                    download_url=f"/api/download/{filename}",
                    filename=filename,
                )
            )
        except Exception as exc:
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail=f"PDF rendering failed for {doc_type.value}: {exc}",
            ) from exc

    return GenerationResponse(
        documents=documents,
        session_id=session_id,
    )
