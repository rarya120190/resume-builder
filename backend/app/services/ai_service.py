"""
app/services/ai_service.py - AI-Powered Resume & Cover Letter Generator

PURPOSE:
    Core business logic service. Takes a UserProfileRequest + optional
    master resume text and uses OpenAI GPT-4o to generate:
      1. A tailored, ATS-optimized resume (returned as HTML)
      2. A professional, personalized cover letter (returned as HTML)

    The generated HTML is then passed to the PDF service for rendering.

HOW IT FITS IN:
    API Router → AIService.generate() → returns HTML strings
                                      → PDFService.render() → PDF files

CUSTOMIZATION:
    - Swap out the OpenAI client for Ollama (local LLM) by changing
      `_get_client()` — the prompt structure stays identical.
    - Tune the system prompts in `_resume_system_prompt` and
      `_cover_letter_system_prompt` to change writing style/format.
    - Adjust `temperature` for more creative (higher) or conservative (lower) output.

EXTENDING:
    - Add `generate_linkedin_summary()` for LinkedIn About section
    - Add `tailor_skills()` to reorder skills based on JD keyword matching
    - Add streaming support via `stream=True` for real-time UI updates
"""

from __future__ import annotations

from app.config import settings
from app.models.user_profile import UserProfileRequest, DocumentType


class AIService:
    """
    OOP service class encapsulating all AI generation logic.
    Instantiate once (as a singleton) and reuse across requests.
    """

    def __init__(self) -> None:
        self._client = self._build_client()

    # ── Client Setup ─────────────────────────────────────────────────

    def _build_client(self):
        """
        Build the OpenAI client.
        Swap this for an Ollama or Anthropic client if preferred.
        """
        try:
            from openai import OpenAI
            return OpenAI(api_key=settings.openai_api_key)
        except ImportError:
            raise RuntimeError("openai package not installed. Run: pip install openai")

    # ── Public API ────────────────────────────────────────────────────

    async def generate(
        self,
        profile: UserProfileRequest,
        master_resume_text: str | None = None,
    ) -> dict[str, str]:
        """
        Generate resume and/or cover letter HTML based on user profile.

        Args:
            profile: Validated UserProfileRequest model.
            master_resume_text: Optional raw text from uploaded master resume.

        Returns:
            Dict with keys 'resume_html' and/or 'cover_letter_html'.
        """
        result: dict[str, str] = {}

        if profile.document_type in (DocumentType.RESUME, DocumentType.BOTH):
            result["resume_html"] = await self._generate_resume(
                profile, master_resume_text
            )

        if profile.document_type in (DocumentType.COVER_LETTER, DocumentType.BOTH):
            result["cover_letter_html"] = await self._generate_cover_letter(
                profile, master_resume_text
            )

        return result

    # ── Private Generation Methods ────────────────────────────────────

    async def _generate_resume(
        self, profile: UserProfileRequest, master_text: str | None
    ) -> str:
        """Generate an ATS-optimized resume as an HTML string."""
        user_prompt = self._build_resume_prompt(profile, master_text)
        return self._call_llm(self._resume_system_prompt(), user_prompt)

    async def _generate_cover_letter(
        self, profile: UserProfileRequest, master_text: str | None
    ) -> str:
        """Generate a personalized cover letter as an HTML string."""
        user_prompt = self._build_cover_letter_prompt(profile, master_text)
        return self._call_llm(self._cover_letter_system_prompt(), user_prompt)

    def _call_llm(self, system_prompt: str, user_prompt: str) -> str:
        """
        Make a synchronous OpenAI chat completion call.
        Returns the raw HTML string from the model.
        """
        response = self._client.chat.completions.create(
            model=settings.openai_model,
            temperature=0.4,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )
        return response.choices[0].message.content.strip()

    # ── Prompt Builders ───────────────────────────────────────────────

    def _build_resume_prompt(
        self, p: UserProfileRequest, master_text: str | None
    ) -> str:
        skills_str = ", ".join(p.skills)
        location_str = f"\nLocation: {p.location}" if p.location else ""
        sub_prof = f" ({p.sub_profession})" if p.sub_profession else ""
        master_section = (
            f"\n\n--- MASTER RESUME (user's existing experience) ---\n{master_text}"
            if master_text
            else "\n\n(No master resume uploaded — generate best-effort based on profile.)"
        )

        return f"""
Generate a professional, ATS-optimized resume in clean HTML format.

CANDIDATE DETAILS:
Name: {p.full_name}
Email: {p.email}
Phone: {p.phone_number}
LinkedIn: {p.linkedin_url}{location_str}
Profession: {p.profession.value}{sub_prof}
Skills: {skills_str}

JOB DESCRIPTION THE CANDIDATE IS APPLYING TO:
{p.job_description}
{master_section}

INSTRUCTIONS:
- Return ONLY valid HTML (no markdown, no code fences).
- Use a clean, professional single-column layout suitable for PDF rendering.
- Include sections: Header (name/contact), Summary, Experience, Skills, Education.
- Tailor the Summary and Skills sections to match the job description keywords.
- If master resume text is provided, extract and incorporate real experience/education.
- Do NOT invent or fabricate work experience not present in the master resume.
- Highlight skills that match the job description.
- Use <h1> for name, <h2> for section headers, <ul> for lists.
- The header MUST include: name, email, phone, LinkedIn URL{', location' if p.location else ''}.
""".strip()

    def _build_cover_letter_prompt(
        self, p: UserProfileRequest, master_text: str | None
    ) -> str:
        skills_str = ", ".join(p.skills[:8])
        sub_prof = f" ({p.sub_profession})" if p.sub_profession else ""
        master_section = (
            f"\n\n--- MASTER RESUME CONTEXT ---\n{master_text[:1500]}"
            if master_text
            else ""
        )

        return f"""
Write a compelling, personalized cover letter in clean HTML format.

CANDIDATE:
Name: {p.full_name}
Email: {p.email}
Profession: {p.profession.value}{sub_prof}
Top Skills: {skills_str}

JOB DESCRIPTION:
{p.job_description}
{master_section}

INSTRUCTIONS:
- Return ONLY valid HTML (no markdown, no code fences).
- 3–4 paragraphs: opening hook, value proposition, specific fit, call to action.
- Reference specific requirements from the job description.
- Professional but personable tone.
- Sign off with the candidate's full name.
- Use <p> tags for paragraphs, <h2> for "Cover Letter" heading.
""".strip()

    # ── System Prompts ────────────────────────────────────────────────

    @staticmethod
    def _resume_system_prompt() -> str:
        return (
            "You are an expert resume writer with 15 years of experience helping "
            "professionals land interviews at top companies. You specialize in writing "
            "ATS-optimized resumes that are concise, impactful, and tailored to specific "
            "job descriptions. You output clean, semantic HTML only — no markdown."
        )

    @staticmethod
    def _cover_letter_system_prompt() -> str:
        return (
            "You are a professional career coach and expert cover letter writer. "
            "You craft compelling, personalized cover letters that highlight the "
            "candidate's most relevant experience and enthusiasm for the specific role. "
            "You output clean HTML only — no markdown."
        )


# Module-level singleton
ai_service = AIService()
