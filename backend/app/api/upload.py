"""
app/api/upload.py - Master Resume Upload Endpoint

PURPOSE:
    Handles the one-time upload of a user's master resume (PDF or DOCX).
    Parses it to plain text and returns a file_id for use in generation.

ENDPOINT:
    POST /api/upload/resume
    Content-Type: multipart/form-data
    Body: file (PDF or DOCX)

RESPONSE:
    {
        "success": true,
        "file_id": "uuid-string",
        "filename": "my_resume.pdf",
        "parsed_content_preview": "First 300 chars..."
    }

HOW TO USE FROM FRONTEND:
    const formData = new FormData();
    formData.append('file', selectedFile);
    const res = await fetch('/api/upload/resume', { method: 'POST', body: formData });
    const { file_id } = await res.json();
    // Store file_id and send it with the generation request
"""

from __future__ import annotations

import shutil
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile, status

from app.config import settings
from app.models.user_profile import ErrorResponse, UploadResponse
from app.utils.document_parser import DocumentParser
from app.utils.file_store import file_store

router = APIRouter(prefix="/upload", tags=["Upload"])

_parser = DocumentParser()

ALLOWED_CONTENT_TYPES = {
    "application/pdf",
    "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
    "application/msword",
}
MAX_BYTES = settings.max_upload_size_mb * 1024 * 1024


@router.post(
    "/resume",
    response_model=UploadResponse,
    responses={400: {"model": ErrorResponse}, 500: {"model": ErrorResponse}},
    summary="Upload master resume (PDF or DOCX)",
    description=(
        "Upload your existing master resume once. It will be parsed and "
        "used as context for all future generation requests. "
        "Returns a `file_id` to include in generation requests."
    ),
)
async def upload_resume(
    file: UploadFile = File(..., description="PDF or DOCX master resume"),
) -> UploadResponse:
    """
    Accept a PDF or DOCX resume, parse it, store the text, and return a file_id.
    """
    # ── Validation ─────────────────────────────────────────────────
    if file.content_type not in ALLOWED_CONTENT_TYPES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file type '{file.content_type}'. Upload a PDF or DOCX.",
        )

    # Read once for size check
    contents = await file.read()
    if len(contents) > MAX_BYTES:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"File too large. Maximum size is {settings.max_upload_size_mb} MB.",
        )

    # ── Save to disk temporarily ───────────────────────────────────
    suffix = Path(file.filename or "resume.pdf").suffix.lower()
    temp_path = settings.upload_path / f"{uuid.uuid4().hex}{suffix}"

    try:
        temp_path.write_bytes(contents)

        # ── Parse ──────────────────────────────────────────────────
        parsed_text = _parser.parse(temp_path)

        if not parsed_text.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Could not extract text from the uploaded file. "
                       "Ensure the PDF is not image-only (scanned).",
            )

        # ── Store & return ─────────────────────────────────────────
        file_id = file_store.save(parsed_text)

        return UploadResponse(
            message="Resume uploaded and parsed successfully.",
            file_id=file_id,
            filename=file.filename or "resume",
            parsed_content_preview=_parser.get_preview(parsed_text),
        )

    except HTTPException:
        raise
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to process file: {exc}",
        ) from exc
    finally:
        # Always clean up temp file
        if temp_path.exists():
            temp_path.unlink(missing_ok=True)
