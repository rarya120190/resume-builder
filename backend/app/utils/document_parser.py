"""
app/utils/document_parser.py - Master Resume File Parser

PURPOSE:
    Parses uploaded PDF and DOCX master resume files into plain text.
    This extracted text is fed into the AI prompt as context so the
    generated resume/cover letter reflects the user's real experience.

SUPPORTED FORMATS:
    - PDF  (.pdf)  via PyMuPDF (fitz)
    - DOCX (.docx) via python-docx

HOW IT FITS IN:
    UploadRouter → DocumentParser → extracted text stored by file_id
    GenerationRouter → loads extracted text → feeds to AIService prompt

EXTENDING:
    Add support for .txt or .rtf files by adding new elif branches
    in the `parse()` method.
"""

from __future__ import annotations

import io
from pathlib import Path


class DocumentParser:
    """
    OOP wrapper around file parsing libraries.
    Handles PDF and DOCX formats transparently.
    """

    SUPPORTED_EXTENSIONS = {".pdf", ".docx"}

    def parse(self, file_path: Path) -> str:
        """
        Parse a resume file and return its full text content.

        Args:
            file_path: Absolute path to the uploaded file.

        Returns:
            Extracted plain text string.

        Raises:
            ValueError: If the file extension is not supported.
            RuntimeError: If parsing fails.
        """
        ext = file_path.suffix.lower()

        if ext == ".pdf":
            return self._parse_pdf(file_path)
        elif ext == ".docx":
            return self._parse_docx(file_path)
        else:
            raise ValueError(
                f"Unsupported file type '{ext}'. "
                f"Accepted: {', '.join(self.SUPPORTED_EXTENSIONS)}"
            )

    def _parse_pdf(self, file_path: Path) -> str:
        """Extract text from a PDF using PyMuPDF."""
        try:
            import fitz  # PyMuPDF

            text_parts: list[str] = []
            with fitz.open(str(file_path)) as doc:
                for page in doc:
                    text_parts.append(page.get_text())
            return "\n".join(text_parts).strip()
        except ImportError:
            raise RuntimeError("PyMuPDF not installed. Run: pip install pymupdf")
        except Exception as e:
            raise RuntimeError(f"Failed to parse PDF: {e}") from e

    def _parse_docx(self, file_path: Path) -> str:
        """Extract text from a DOCX using python-docx."""
        try:
            from docx import Document

            doc = Document(str(file_path))
            paragraphs = [p.text for p in doc.paragraphs if p.text.strip()]
            return "\n".join(paragraphs).strip()
        except ImportError:
            raise RuntimeError("python-docx not installed. Run: pip install python-docx")
        except Exception as e:
            raise RuntimeError(f"Failed to parse DOCX: {e}") from e

    def get_preview(self, text: str, chars: int = 300) -> str:
        """Return a short preview of parsed text for UI confirmation."""
        return text[:chars] + ("..." if len(text) > chars else "")
