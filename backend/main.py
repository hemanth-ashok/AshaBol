"""FastAPI application: stateless requests and static single-page frontend."""
from __future__ import annotations
import json
import os
from pathlib import Path
from datetime import date
from fastapi import FastAPI, HTTPException
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
from backend.dialogue import dialogue_turn
from backend.exporter import export_record
from backend.schemas import TurnRequest, TurnResponse, ExportRequest, HealthResponse
from backend.validators import statuses
from backend.readback import readback, missing_prompt

ROOT = Path(__file__).resolve().parents[1]
app = FastAPI(title="AshaBol", version="0.1.0", description="Synthetic-data voice-first ANC visit recorder. No medical advice.")
app.mount("/static", StaticFiles(directory=ROOT / "frontend"), name="static")


@app.get("/", include_in_schema=False)
def home() -> FileResponse:
    return FileResponse(ROOT / "frontend" / "index.html")


@app.get("/manus-routes.json", include_in_schema=False)
def route_manifest() -> FileResponse:
    return FileResponse(ROOT / "public" / "manus-routes.json", media_type="application/json")


@app.get("/api/health", response_model=HealthResponse)
def health() -> dict[str, str]:
    return {"status": "ok", "llm_assist": "enabled" if os.getenv("LLM_API_KEY") else "key not set"}


@app.post("/api/turn", response_model=TurnResponse)
def turn(payload: TurnRequest) -> dict:
    session = payload.session
    today = payload.today or date.today().isoformat()
    state, record, say_hi, issues = dialogue_turn(session.state, session.record, payload.utterance, today)
    _, roman_readback = readback(record)
    phase = state.get("phase", "LISTENING") if isinstance(state, dict) else state
    if phase == "MISSING_PROMPT":
        _, prompt_roman = missing_prompt(state.get("prompted_field", ""))
        say_roman = f"Maine suna: {roman_readback}. {prompt_roman}"
    elif phase == "REVIEW":
        say_roman = f"{roman_readback}. Sahi hai?"
    elif phase == "DONE":
        say_roman = "Record taiyar hai. Ise aaj ki list mein save ya export karein."
    elif phase == "CORRECTING":
        say_roman = f"Maine suna: {roman_readback}. Kripya value dobara batayein."
    else:
        say_roman = "Kripya apni baat dobara batayein."
    return {"state": state, "record": record, "statuses": statuses(record), "issues": issues, "say_hi": say_hi, "say_roman": say_roman}


@app.post("/api/export")
def export(payload: ExportRequest) -> dict[str, str]:
    try:
        return {"format": payload.format, "text": export_record(payload.record, payload.format)}
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.get("/api/samples")
def samples() -> list[dict[str, str]]:
    with (ROOT / "data" / "sample_notes.json").open(encoding="utf-8") as handle:
        rows = json.load(handle)
    return [{"id": row["id"], "label": row["label"], "transcript": row["transcript"]} for row in rows[:4]]
