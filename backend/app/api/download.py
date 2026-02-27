"""
app/api/download.py - PDF Download Endpoint

PURPOSE:
    Serves generated PDF files for download.
    The frontend receives a download_url from the generate endpoint
    and opens or fetches this URL to get the PDF binary.

ENDPOINT:
    GET /api/download/{filename}

SECURITY:
    - Only filenames from the `generated/` output directory are served
    - Path traversal attacks are prevented by resolving absolute paths
    - Files outside the output directory return 404

HOW IT'S USED:
    1. Call POST /api/generate → get download_url in response
    2. Open window.open(download_url) or fetch() to download the PDF
"""

from __future__ import annotations

from pathlib import Path

from fastapi import APIRouter, HTTPException, status
from fastapi.responses import FileResponse

from app.config import settings

router = APIRouter(prefix="/download", tags=["Download"])


@router.get(
    "/{filename}",
    summary="Download a generated PDF document",
    response_class=FileResponse,
)
async def download_document(filename: str) -> FileResponse:
    """
    Serve a generated PDF file by filename.
    Filename is obtained from the generation response's `download_url`.
    """
    # Security: resolve and confirm the file is inside the output directory
    output_dir = settings.output_path.resolve()
    file_path = (output_dir / filename).resolve()

    # Prevent path traversal
    if not str(file_path).startswith(str(output_dir)):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid filename.",
        )

    if not file_path.exists() or not file_path.is_file():
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=f"File '{filename}' not found. It may have expired.",
        )

    return FileResponse(
        path=str(file_path),
        media_type="application/pdf",
        filename=filename,
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
