from typing import Literal

from fastapi import Header, HTTPException
from pydantic import BaseModel, Field, field_validator

Lang = Literal["te", "hi", "en"]
Role = Literal["operator", "engineer", "supervisor"]


class Actor(BaseModel):
    name: str
    role: Role


def get_actor(x_actor_name: str = Header(...), x_actor_role: str = Header(...)) -> Actor:
    """Demo identity from headers (role switcher in the UI). A real deployment
    would use SSO; the server still enforces every role rule."""
    if x_actor_role not in ("operator", "engineer", "supervisor"):
        raise HTTPException(400, "X-Actor-Role must be operator, engineer or supervisor")
    if not x_actor_name.strip():
        raise HTTPException(400, "X-Actor-Name is required")
    return Actor(name=x_actor_name.strip(), role=x_actor_role)


class UnderstandIn(BaseModel):
    text: str = Field(min_length=1, max_length=2000)
    language: Lang
    machine_id: str | None = None


class IncidentIn(BaseModel):
    machine_id: str
    language: Lang
    transcript: str = Field(min_length=1, max_length=2000)
    transcript_source: Literal["browser", "sarvam", "manual"]
    alarm_code: str | None = Field(default=None, pattern=r"^\d{2,5}$")
    symptoms: list[str] = []
    production_impact: Literal["line_stopped", "running_slow", "no_impact"] | None = None

    @field_validator("symptoms")
    @classmethod
    def _symptoms_or_alarm(cls, v):
        return list(dict.fromkeys(v))


class AnswerIn(BaseModel):
    utterance: str = Field(min_length=1, max_length=500)
    via: Literal["voice", "button", "typed"] = "voice"


class NoteIn(BaseModel):
    note: str | None = None


class StatusIn(BaseModel):
    status: Literal["IN_PROGRESS", "ESCALATED"]
    note: str | None = None


class CardProposal(BaseModel):
    language: Lang = "en"
    title: str = Field(min_length=3, max_length=200)
    cause: str = Field(min_length=3, max_length=500)
    steps: list[str] = Field(min_length=1, max_length=8)
    # Optional: where on the machine each step points (same order as steps).
    parts: list[str | None] | None = None
    include_power_gate: bool = True
    warning: str | None = None


class ResolutionIn(BaseModel):
    diagnosis: str = Field(min_length=3, max_length=1000)
    corrective_action: str = Field(min_length=3, max_length=1000)
    follow_up: str | None = Field(default=None, max_length=1000)
    propose_card: CardProposal | None = None


class CardReviewIn(BaseModel):
    approve: bool
    note: str | None = Field(default=None, max_length=500)
    translations: dict[str, dict[str, str]] | None = None


class HandoverIn(BaseModel):
    language: Lang = "en"


class TTSIn(BaseModel):
    text: str = Field(min_length=1, max_length=2500)
    language: Lang


class ExplainIn(BaseModel):
    incident_id: str
