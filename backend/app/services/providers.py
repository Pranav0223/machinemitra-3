"""Optional external providers. Each is off unless its key is set.

Nothing in the core workflow depends on these. When a provider is off or
fails, callers get ProviderUnavailable and fall back (browser speech, card
text). We never pretend a provider call succeeded.
"""
import httpx

from .. import config
from . import safety_service

LANG_CODES = {"te": "te-IN", "hi": "hi-IN", "en": "en-IN"}


class ProviderUnavailable(Exception):
    pass


def sarvam_transcribe(audio: bytes, filename: str, content_type: str, lang: str) -> str:
    if not config.SARVAM_API_KEY:
        raise ProviderUnavailable("SARVAM_API_KEY not set")
    if not audio:
        raise ValueError("Empty audio")
    try:
        r = httpx.post(
            "https://api.sarvam.ai/speech-to-text",
            headers={"api-subscription-key": config.SARVAM_API_KEY},
            data={"model": config.SARVAM_STT_MODEL, "language_code": LANG_CODES.get(lang, "unknown"),
                  "mode": "codemix"},
            files={"file": (filename, audio, content_type or "audio/webm")},
            timeout=config.HTTP_TIMEOUT_S,
        )
        r.raise_for_status()
        return r.json().get("transcript", "")
    except httpx.HTTPError as e:
        raise ProviderUnavailable(f"Sarvam STT failed: {e}") from e


def sarvam_tts(text: str, lang: str) -> str:
    """Returns base64 WAV audio."""
    if not config.SARVAM_API_KEY:
        raise ProviderUnavailable("SARVAM_API_KEY not set")
    body = {"text": text[:2500], "language_code": LANG_CODES.get(lang, "en-IN"), "model": config.SARVAM_TTS_MODEL}
    if config.SARVAM_TTS_SPEAKER:
        body["speaker"] = config.SARVAM_TTS_SPEAKER
    try:
        r = httpx.post("https://api.sarvam.ai/text-to-speech",
                       headers={"api-subscription-key": config.SARVAM_API_KEY},
                       json=body, timeout=config.HTTP_TIMEOUT_S)
        r.raise_for_status()
        audios = r.json().get("audios") or []
        if not audios:
            raise ProviderUnavailable("Sarvam TTS returned no audio")
        return audios[0]
    except httpx.HTTPError as e:
        raise ProviderUnavailable(f"Sarvam TTS failed: {e}") from e


def llm_chat(system: str, user: str) -> str:
    if not config.LLM_API_KEY:
        raise ProviderUnavailable("LLM_API_KEY not set")
    try:
        r = httpx.post(f"{config.LLM_BASE_URL}/chat/completions",
                       headers={"Authorization": f"Bearer {config.LLM_API_KEY}"},
                       json={"model": config.LLM_MODEL, "temperature": 0.2,
                             "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}]},
                       timeout=config.HTTP_TIMEOUT_S)
        r.raise_for_status()
        return r.json()["choices"][0]["message"]["content"].strip()
    except (httpx.HTTPError, KeyError, IndexError) as e:
        raise ProviderUnavailable(f"LLM call failed: {e}") from e


LANG_NAMES = {"te": "Telugu", "hi": "Hindi", "en": "English"}


def explain_step(step_text: str, lang: str) -> dict:
    """Optional: rephrase an approved step more simply. The approved text
    remains the authority; the rephrasing is safety-filtered and labelled."""
    system = ("You rephrase ONE approved factory operator instruction in simpler words. "
              "Do not add steps, tools, numbers or actions that are not in the instruction. "
              f"Reply in {LANG_NAMES.get(lang, 'English')} only, at most two short sentences. "
              "Keep machine IDs, alarm codes and button names exactly as written.")
    text = llm_chat(system, step_text)
    if safety_service.unsafe_reasons(text):
        raise ProviderUnavailable("LLM rephrasing blocked by safety filter")
    return {"text": text, "label": "AI rephrasing of the approved step - follow the approved step if they differ"}


def translate_for_review(text: str, src: str, dst: str) -> str:
    system = (f"Translate this factory operator instruction from {LANG_NAMES[src]} to {LANG_NAMES[dst]}. "
              "Keep machine IDs, alarm codes, button names and numbers unchanged. Output only the translation.")
    out = llm_chat(system, text)
    if safety_service.unsafe_reasons(out):
        raise ProviderUnavailable("Translation blocked by safety filter")
    return out
