
"""
StudyPilot - Gemini Provider

Purpose:
Connect StudyPilot to Google's Gemini API
and generate text responses.
"""

from google import genai
from backend.config import GEMINI_API_KEY


MODEL_NAME = "gemini-3.5-flash-lite"


def get_gemini_client():
    """Create a Gemini client using the API key from .env."""

    if not GEMINI_API_KEY:
        raise RuntimeError(
            "GEMINI_API_KEY is missing. Check your .env file."
        )

    return genai.Client(api_key=GEMINI_API_KEY)


def generate_text(prompt: str) -> str:
    """Send a prompt to Gemini and return its response."""

    if not prompt or not prompt.strip():
        raise ValueError("Prompt cannot be empty.")

    client = get_gemini_client()

    response = client.models.generate_content(
        model=MODEL_NAME,
        contents=prompt
    )

    if not response.text:
        raise RuntimeError("Gemini returned an empty response.")

    return response.text
