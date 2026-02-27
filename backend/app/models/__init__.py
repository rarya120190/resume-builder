"""
app/models/__init__.py
Exports all models for clean imports elsewhere in the app.
"""

from .user_profile import (
    UserProfileRequest,
    GeneratedDocument,
    GenerationResponse,
    UploadResponse,
    ErrorResponse,
    Profession,
    DocumentType,
)

__all__ = [
    "UserProfileRequest",
    "GeneratedDocument",
    "GenerationResponse",
    "UploadResponse",
    "ErrorResponse",
    "Profession",
    "DocumentType",
]
