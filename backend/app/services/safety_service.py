"""Safety boundaries enforced in code, not delegated to a model.

1. Safety-critical symptoms (smoke, sparks, burning smell, injury) skip all
   operator checks and escalate immediately.
2. Any procedural text that is not from an approved card (engineer proposals,
   optional LLM explanations) passes through a deny-list filter first.
"""
import re

from .language_service import SAFETY_CRITICAL

# Phrases that must never appear in instructions shown to an operator.
UNSAFE_PATTERNS = [
    r"bypass", r"by-pass", r"override\s+(the\s+)?(interlock|guard|safety)",
    r"disable\s+(the\s+)?(interlock|guard|safety|alarm|sensor)",
    r"(tape|tie|wedge|jumper)\s+(the\s+)?(door|interlock|switch|sensor)",
    r"remove\s+(the\s+)?(guard|cover|safety)",
    r"open\s+(the\s+)?(electrical|control)\s+(panel|cabinet|box)",
    r"while\s+(it\s+is\s+|the\s+machine\s+is\s+)?running",
    r"touch\s+(the\s+)?(pressuri[sz]ed|live|hot)",
    r"బైపాస్", r"ఇంటర్‌లాక్ ఆఫ్", r"ప్యానెల్ తెరవండి", r"గార్డ్ తీసేయండి",
    r"बाईपास", r"बायपास", r"इंटरलॉक बंद कर", r"पैनल खोल", r"गार्ड हटा",
]
_UNSAFE = [re.compile(p, re.IGNORECASE) for p in UNSAFE_PATTERNS]


def is_safety_critical(symptoms: list[str]) -> bool:
    return any(s in SAFETY_CRITICAL for s in symptoms)


def unsafe_reasons(text: str) -> list[str]:
    """Return the unsafe phrases found (empty list = passes the filter)."""
    found = []
    for rx in _UNSAFE:
        m = rx.search(text or "")
        if m:
            found.append(m.group(0))
    return found


def check_steps(steps: list[str]) -> list[str]:
    problems = []
    for i, s in enumerate(steps, 1):
        for r in unsafe_reasons(s):
            problems.append(f"Step {i}: unsafe instruction '{r}'")
    return problems
