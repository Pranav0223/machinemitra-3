"""Runtime configuration. Every external provider is optional.

The app must start and complete the full workflow with NO keys set.
Keys only switch on optional server-side providers (Sarvam STT/TTS, an LLM).
"""
import os
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DATA_DIR = Path(os.getenv("MM_DATA_DIR", BASE_DIR / "data"))
DOCS_DIR = DATA_DIR / "docs"
DB_PATH = Path(os.getenv("MM_DB_PATH", DATA_DIR / "machinemitra.db"))

SARVAM_API_KEY = os.getenv("SARVAM_API_KEY", "").strip()
SARVAM_STT_MODEL = os.getenv("SARVAM_STT_MODEL", "saaras:v4")
SARVAM_TTS_MODEL = os.getenv("SARVAM_TTS_MODEL", "bulbul:v3")
SARVAM_TTS_SPEAKER = os.getenv("SARVAM_TTS_SPEAKER", "")  # empty = model default

# Any OpenAI-compatible chat completions endpoint.
LLM_API_KEY = os.getenv("LLM_API_KEY", "").strip()
LLM_BASE_URL = os.getenv("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
LLM_MODEL = os.getenv("LLM_MODEL", "gpt-4o-mini")

HTTP_TIMEOUT_S = float(os.getenv("MM_HTTP_TIMEOUT", "20"))

SUPPORTED_LANGS = ("te", "hi", "en")

# Shift windows (local plant time, 24h). Demo plant runs 3 shifts.
SHIFTS = {"A": (6, 14), "B": (14, 22), "C": (22, 6)}


def provider_status() -> dict:
    """Machine-readable modes. The UI shows them in a small System popover."""
    return {
        "speech_to_text": "sarvam" if SARVAM_API_KEY else "browser",
        "text_to_speech": "sarvam" if SARVAM_API_KEY else "browser",
        "llm": "enabled" if LLM_API_KEY else "off",
        "retrieval": "local",
        "labels": {
            "speech": "Sarvam (saaras / bulbul)" if SARVAM_API_KEY else "Browser speech (Sarvam optional)",
            "guidance": "Rule-based, offline (no AI needed)",
            "search": "Local keyword search over manuals",
            "llm": "Optional helper for translation drafts" if LLM_API_KEY else "Not used (optional)",
        },
    }
