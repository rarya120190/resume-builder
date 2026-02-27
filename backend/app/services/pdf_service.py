"""
app/services/pdf_service.py - HTML → PDF Renderer

PURPOSE:
    Takes generated HTML (from AIService) and renders it to a PDF file
    using WeasyPrint. The PDF is saved to the output directory and a
    download URL is returned to the frontend.

HOW IT FITS IN:
    AIService → html string → PDFService.render() → saved PDF → download URL

WHY WEASYPRINT:
    - Pure Python, no external binary dependencies like wkhtmltopdf
    - Full CSS support (fonts, margins, page breaks)
    - Open source (BSD license)

CUSTOMIZATION:
    - Edit `BASE_CSS` below to change resume/letter visual styling
    - Adjust page size (A4 vs Letter) in the CSS @page rule
    - Add custom fonts by referencing them in the CSS

EXTENDING:
    - Add watermark support
    - Add page numbers in footer
    - Support multiple page templates (modern, classic, minimal)
"""

from __future__ import annotations

import uuid
from pathlib import Path

from app.config import settings
from app.models.user_profile import DocumentType

# Professional CSS applied to all generated documents
BASE_CSS = """
@page {
    size: Letter;
    margin: 0.75in 0.85in;
}

* {
    box-sizing: border-box;
    margin: 0;
    padding: 0;
}

body {
    font-family: 'Georgia', 'Times New Roman', serif;
    font-size: 10.5pt;
    line-height: 1.5;
    color: #1a1a1a;
}

h1 {
    font-size: 22pt;
    font-weight: 700;
    color: #1a1a2e;
    margin-bottom: 2px;
    letter-spacing: 0.5px;
}

h2 {
    font-size: 12pt;
    font-weight: 700;
    color: #1a1a2e;
    text-transform: uppercase;
    letter-spacing: 1px;
    border-bottom: 1.5px solid #1a1a2e;
    padding-bottom: 2px;
    margin-top: 14px;
    margin-bottom: 6px;
}

h3 {
    font-size: 10.5pt;
    font-weight: 700;
    margin-bottom: 1px;
}

p {
    margin-bottom: 6px;
}

ul {
    padding-left: 16px;
    margin-bottom: 6px;
}

li {
    margin-bottom: 2px;
}

a {
    color: #0077b5;
    text-decoration: none;
}

.contact-info {
    font-size: 9.5pt;
    color: #444;
    margin-bottom: 10px;
}

.contact-info span {
    margin-right: 14px;
}

.job-title {
    font-size: 11pt;
    color: #555;
    font-style: italic;
    margin-bottom: 8px;
}

.date-range {
    font-size: 9.5pt;
    color: #666;
    float: right;
}
"""


class PDFService:
    """
    OOP service class for rendering HTML documents to PDF files.
    Uses WeasyPrint under the hood.
    """

    def __init__(self) -> None:
        self._output_dir = settings.output_path

    def render(self, html: str, doc_type: DocumentType) -> tuple[str, str]:
        """
        Render HTML to a PDF file.

        Args:
            html: Full HTML string to render.
            doc_type: Used to set the output filename prefix.

        Returns:
            Tuple of (absolute file path, filename).
        """
        try:
            from weasyprint import HTML, CSS
        except ImportError:
            raise RuntimeError(
                "WeasyPrint not installed. Run: pip install weasyprint"
            )

        filename = f"{doc_type.value}_{uuid.uuid4().hex[:8]}.pdf"
        output_path = self._output_dir / filename

        full_html = self._wrap_html(html)

        HTML(string=full_html).write_pdf(
            str(output_path),
            stylesheets=[CSS(string=BASE_CSS)],
        )

        return str(output_path), filename

    @staticmethod
    def _wrap_html(body_html: str) -> str:
        """Wrap partial HTML body content in a full HTML document."""
        # If the model already returned a full document, use it as-is
        if body_html.strip().lower().startswith("<!doctype") or "<html" in body_html.lower():
            return body_html

        return f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8" />
  <title>Document</title>
</head>
<body>
{body_html}
</body>
</html>"""


# Module-level singleton
pdf_service = PDFService()
