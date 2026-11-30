"""Pydantic API models and canonical record construction."""
from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field

FieldStatus = Literal["confirmed", "heard", "missing", "check"]
FIELD_ORDER = [
    "name", "age_years", "months_pregnant", "bp_systolic", "bp_diastolic",
    "weight_kg", "haemoglobin_g_dl", "iron_tablets_given", "next_visit_date",
    "danger_signs",
]
REQUIRED_FIELDS = [
    "name", "age_years", "months_pregnant", "bp_systolic", "bp_diastolic",
    "weight_kg", "haemoglobin_g_dl", "iron_tablets_given", "next_visit_date",
]
FIELD_LABELS_HI = {
    "name": "नाम", "age_years": "उम्र", "months_pregnant": "गर्भ के महीने",
    "bp_systolic": "बीपी ऊपर", "bp_diastolic": "बीपी नीचे", "weight_kg": "वज़न",
    "haemoglobin_g_dl": "हीमोग्लोबिन", "iron_tablets_given": "आयरन की गोलियां",
    "next_visit_date": "अगली मुलाक़ात", "danger_signs": "बताए गए लक्षण",
}


def field(value: Any = None, status: str = "missing", source: str = "", reason: str = "") -> dict[str, Any]:
    return {"value": value, "status": status, "source": source, "reason": reason}


def empty_record() -> dict[str, dict[str, Any]]:
    record = {name: field() for name in FIELD_ORDER}
    record["danger_signs"] = field([], "confirmed", "")
    return record


class SessionPayload(BaseModel):
    state: Any = "LISTENING"
    record: dict[str, Any] = Field(default_factory=empty_record)
    history: list[dict[str, Any]] = Field(default_factory=list)
    focus_field: str | None = None
    prompted_field: str | None = None


class TurnRequest(BaseModel):
    session: SessionPayload = Field(default_factory=SessionPayload)
    utterance: str = ""
    today: str | None = None


class ExportRequest(BaseModel):
    record: dict[str, Any]
    format: Literal["row", "csv", "json"]


class TurnResponse(BaseModel):
    state: Any
    record: dict[str, Any]
    statuses: dict[str, str]
    issues: list[dict[str, str]]
    say_hi: str
    say_roman: str


class HealthResponse(BaseModel):
    status: str
    llm_assist: str
