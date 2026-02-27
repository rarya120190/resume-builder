"""
app/models/user_profile.py - Pydantic Data Models (OOP Layer)

PURPOSE:
    Defines all request/response data shapes using Pydantic v2 models.
    These are the core OOP data classes — every API endpoint uses these.

WHY PYDANTIC:
    - Automatic validation with clear error messages
    - Python type hints = self-documenting code
    - JSON serialization built-in
    - Works as the OOP "Entity" layer without a heavy ORM model per request

HOW TO USE:
    from app.models.user_profile import UserProfileRequest
    profile = UserProfileRequest(**incoming_json_data)

EXTENDING:
    Add new fields here as the product grows. Pydantic will validate them
    automatically and FastAPI will reflect them in the OpenAPI docs.
"""

from __future__ import annotations

from enum import Enum
from typing import Optional
from pydantic import BaseModel, EmailStr, HttpUrl, Field, field_validator


# ─────────────────────────────────────────────
# Enums — keep profession/skill options typed
# ─────────────────────────────────────────────

class Profession(str, Enum):
    SOFTWARE_ENGINEERING = "Software Engineering"
    DATA_SCIENCE = "Data Science"
    PRODUCT_MANAGEMENT = "Product Management"
    DESIGN = "Design / UX"
    MARKETING = "Marketing"
    FINANCE = "Finance"
    SALES = "Sales"
    OPERATIONS = "Operations"
    HEALTHCARE = "Healthcare"
    EDUCATION = "Education"
    LEGAL = "Legal"
    OTHER = "Other"


class DocumentType(str, Enum):
    RESUME = "resume"
    COVER_LETTER = "cover_letter"
    BOTH = "both"


# ─────────────────────────────────────────────
# Core Profile — the main input form model
# ─────────────────────────────────────────────

class UserProfileRequest(BaseModel):
    """
    Represents all data submitted by the user to generate documents.

    Fields marked Optional are not required by the user.
    LinkedIN and location are validated for correct format.
    """

    # Personal Info (required)
    full_name: str = Field(
        ...,
        min_length=2,
        max_length=100,
        examples=["Jane Doe"],
        description="User's full legal name",
    )
    email: EmailStr = Field(
        ...,
        examples=["jane.doe@email.com"],
        description="Contact email address",
    )
    phone_number: str = Field(
        ...,
        min_length=7,
        max_length=20,
        examples=["+1 (555) 867-5309"],
        description="Phone number in any standard format",
    )
    linkedin_url: str = Field(
        ...,
        examples=["https://linkedin.com/in/janedoe"],
        description="Full LinkedIn profile URL",
    )

    # Location (optional — user's choice)
    location: Optional[str] = Field(
        default=None,
        max_length=100,
        examples=["San Francisco, CA"],
        description="City/State or City/Country — optional",
    )

    # Professional Info
    profession: Profession = Field(
        ...,
        description="Primary profession the user works in",
    )
    sub_profession: Optional[str] = Field(
        default=None,
        max_length=100,
        examples=["Machine Learning Engineer", "Frontend Developer"],
        description="More specific role within the profession (optional)",
    )

    # Skills (multi-select)
    skills: list[str] = Field(
        ...,
        min_length=1,
        examples=[["Python", "React", "PostgreSQL", "Docker"]],
        description="List of skills the user has acquired",
    )

    # Job they are applying to
    job_description: str = Field(
        ...,
        min_length=50,
        examples=["We are looking for a Senior Software Engineer..."],
        description="Full text of the job description being applied to",
    )

    # What to generate
    document_type: DocumentType = Field(
        default=DocumentType.BOTH,
        description="Whether to generate resume, cover letter, or both",
    )

    @field_validator("linkedin_url")
    @classmethod
    def validate_linkedin(cls, v: str) -> str:
        if "linkedin.com" not in v.lower():
            raise ValueError("Must be a valid LinkedIn profile URL")
        return v.strip()

    @field_validator("skills")
    @classmethod
    def validate_skills(cls, v: list[str]) -> list[str]:
        cleaned = [s.strip() for s in v if s.strip()]
        if not cleaned:
            raise ValueError("At least one skill is required")
        return cleaned


# ─────────────────────────────────────────────
# Response Models
# ─────────────────────────────────────────────

class GeneratedDocument(BaseModel):
    """Returned after successful generation."""
    document_type: DocumentType
    content_html: str = Field(description="Generated HTML content of the document")
    download_url: str = Field(description="URL to download the PDF")
    filename: str


class GenerationResponse(BaseModel):
    """Full API response for a generation request."""
    success: bool = True
    message: str = "Documents generated successfully"
    documents: list[GeneratedDocument] = []
    session_id: str = Field(description="Unique ID for this generation session")


class UploadResponse(BaseModel):
    """Response after uploading a master resume."""
    success: bool = True
    message: str
    file_id: str = Field(description="Reference ID to use in generation requests")
    filename: str
    parsed_content_preview: str = Field(
        description="First 300 chars of parsed resume text for confirmation"
    )


class ErrorResponse(BaseModel):
    """Standard error shape."""
    success: bool = False
    error: str
    detail: Optional[str] = None
