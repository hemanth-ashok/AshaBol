"""Pure, client-session dialogue transitions for voice-led record entry."""
from __future__ import annotations
import copy
import re
from datetime import date
from typing import Any
from backend.extractor import extract_fields
from backend.numbers_hi import find_numbers
from backend.readback import readback, missing_prompt, issue_prompt
from backend.schemas import REQUIRED_FIELDS
from backend.validators import validate_record, missing_fields, mark_confirmed

YES = re.compile(r"\b(?:haan|han|sahi|theek|thik|yes|correct|right)\b|हाँ|हां|सही|ठीक", re.I)
NO = re.compile(r"\b(?:nahi|nahin|no|galat|wrong)\b|नहीं|नही|गलत", re.I)
REPEAT = re.compile(r"\b(?:dobara|phir\s*se|repeat|again)\b|दोबारा|फिर\s*से", re.I)
UNDO = re.compile(r"\b(?:wapas|undo)\b|वापस|पीछे", re.I)
SAVE = re.compile(r"\b(?:save|ho\s*gaya|done)\b|हो\s*गया|सेव", re.I)
FIELD_CUES = {
    "name": r"\b(?:name|naam)\b|नाम", "age_years": r"\b(?:age|umar|saal)\b|उम्र|साल", "months_pregnant": r"\b(?:months?|mahina|mahine|maheene)\b|महीना|महीने|महीनों",
    "bp_systolic": r"bp|blood pressure|बीपी|ब्लड प्रेशर", "bp_diastolic": r"bp|blood pressure|बीपी|ब्लड प्रेशर",
    "weight_kg": r"weight|wazan|वजन|वज़न", "haemoglobin_g_dl": r"hb|haemoglobin|hemoglobin|हीमोग्लोबिन|एचबी",
    "iron_tablets_given": r"iron|ifa|आयरन|गोली", "next_visit_date": r"visit|check[ -]?up|appointment|meeting|date|mulaqat|mulakat|tareekh|अगला|अगली|मुलाक़ात|मुलाकात|मीटिंग|बैठक|तारीख",
}


def _entry(record: dict[str, Any], key: str) -> dict[str, Any]:
    item = record.get(key)
    if isinstance(item, dict) and "value" in item:
        return item
    return {"value": item, "status": "missing", "source": "", "reason": ""}


def _issue_say(record: dict[str, Any], field: str, reason: str) -> str:
    return issue_prompt(reason, field, _entry(record, field).get("value"))[0]


def _merge(record: dict[str, Any], extracted: dict[str, Any]) -> None:
    for key, item in extracted.items():
        if item.get("status") == "heard" and item.get("value") is not None:
            record[key] = copy.deepcopy(item)


def _state_obj(state: str | dict[str, Any]) -> dict[str, Any]:
    if isinstance(state, dict):
        return {"phase": state.get("phase", state.get("state", "LISTENING")), "focus_field": state.get("focus_field"),
                "prompted_field": state.get("prompted_field"), "history": copy.deepcopy(state.get("history", []))}
    return {"phase": state or "LISTENING", "focus_field": None, "prompted_field": None, "history": []}


def _spoken_today(today: date | str | None) -> date:
    if isinstance(today, date):
        return today
    if isinstance(today, str):
        try:
            return date.fromisoformat(today)
        except ValueError:
            pass
    return date.today()


def _answer_for(field: str, utterance: str, today: date) -> dict[str, Any]:
    prefix = {
        "name": "नाम ", "age_years": "उम्र ", "months_pregnant": "गर्भ ",
        "bp_systolic": "BP ", "bp_diastolic": "BP ", "weight_kg": "weight ",
        "haemoglobin_g_dl": "Hb ", "iron_tablets_given": "iron ", "next_visit_date": "next visit ",
    }.get(field, "")
    parsed = extract_fields(prefix + utterance, today)
    bp_fields = ("bp_systolic", "bp_diastolic")
    if field in bp_fields:
        captured_bp = {key: parsed[key] for key in bp_fields if parsed[key]["value"] is not None}
        if len(captured_bp) == len(bp_fields):
            return captured_bp
        if field in captured_bp:
            return captured_bp[field]
        if captured_bp:
            return {}
        other_value_found = any(
            parsed[key]["value"] is not None
            for key in parsed
            if key not in bp_fields and key != "danger_signs"
        )
        numbers = find_numbers(utterance)
        if len(numbers) == 1 and not other_value_found:
            return {"value": int(numbers[0][0]), "status": "heard", "source": utterance, "reason": ""}
    item = parsed.get(field)
    if item and item.get("value") is not None and item.get("status") == "heard":
        return item
    if field == "name":
        marker = re.match(r"^(?:naam|name|नाम)\s*[:,-]?\s*", utterance, flags=re.I)
        value = utterance[marker.end():].strip(" .,।") if marker else ""
        if value and len(value.split()) <= 3 and not re.search(r"\d", value):
            return {"value": value, "status": "heard", "source": utterance, "reason": ""}
    if field == "iron_tablets_given":
        if re.search(r"nahi|nahin|नहीं", utterance, re.I):
            return {"value": False, "status": "heard", "source": utterance, "reason": ""}
        if re.search(r"di|diya|given|दी|दीं|दिए", utterance, re.I):
            return {"value": True, "status": "heard", "source": utterance, "reason": ""}
    return {}


def _read_or_prompt(record: dict[str, Any], phase: dict[str, Any], today: date) -> tuple[dict[str, Any], str, list[dict[str, str]]]:
    issues = validate_record(record, today)
    bad = next((issue for issue in issues if _entry(record, issue["field"]).get("status") == "check"), None)
    if bad:
        phase["phase"] = "CORRECTING"
        phase["focus_field"] = bad["field"]
        heard, _ = readback(record)
        return phase, f"मैंने सुना: {heard} {_issue_say(record, bad['field'], bad['reason'])}", issues
    missing = missing_fields(record, include_check=True)
    if missing:
        field = missing[0]
        phase["phase"] = "MISSING_PROMPT"
        phase["prompted_field"] = field
        phase["focus_field"] = field
        heard, _ = readback(record)
        return phase, f"मैंने सुना: {heard} {missing_prompt(field)[0]}", issues
    phase["phase"] = "REVIEW"
    phase["prompted_field"] = None
    hi, _ = readback(record)
    return phase, hi, issues


def dialogue_turn(state: str | dict[str, Any], record: dict[str, Any], utterance: str, today: date | str | None = None) -> tuple[dict[str, Any], dict[str, Any], str, list[dict[str, str]]]:
    """Apply one utterance and return new state, record, Hindi response and issues."""
    now = _spoken_today(today)
    phase = _state_obj(state)
    phase_name = phase["phase"]
    record = copy.deepcopy(record)
    utterance = (utterance or "").strip()
    if not utterance:
        return phase, record, "कुछ सुनाई नहीं दिया। कृपया फिर बोलें या लिखें।", []

    if UNDO.search(utterance) and phase["history"]:
        record = phase["history"].pop()
        phase, say, issues = _read_or_prompt(record, phase, now)
        return phase, record, "आख़िरी बदलाव वापस किया। " + say, issues

    if phase_name in ("LISTENING", "DONE") and SAVE.search(utterance):
        issues = validate_record(record, now)
        blocked = missing_fields(record, include_check=True)
        if blocked:
            first = blocked[0]
            if _entry(record, first).get("status") == "check":
                phase["phase"] = "CORRECTING"; phase["focus_field"] = first
                reason = _entry(record, first).get("reason", "कृपया दोबारा बताएं")
                return phase, record, _issue_say(record, first, reason), issues
            phase["phase"] = "MISSING_PROMPT"; phase["prompted_field"] = first; phase["focus_field"] = first
            return phase, record, missing_prompt(first)[0], issues
        phase["phase"] = "DONE"
        return phase, record, "रिकॉर्ड तैयार है। इसे आज की सूची में सहेजें या निर्यात करें।", issues

    if phase_name in ("LISTENING", "DONE"):
        phase["history"].append(copy.deepcopy(record))
        _merge(record, extract_fields(utterance, now))
        phase, say, issues = _read_or_prompt(record, phase, now)
        return phase, record, say, issues

    if phase_name == "MISSING_PROMPT" and phase.get("prompted_field"):
        target = phase["prompted_field"]
        phase["history"].append(copy.deepcopy(record))
        answer = _answer_for(target, utterance, now)
        if answer:
            if target in ("bp_systolic", "bp_diastolic") and "value" not in answer:
                updated_fields = list(answer)
                for field, item in answer.items():
                    record[field] = copy.deepcopy(item)
            else:
                updated_fields = [target]
                record[target] = copy.deepcopy(answer)
            issues = validate_record(record, now)
            invalid = next((it for it in issues if it["field"] in updated_fields), None)
            if invalid:
                phase["phase"] = "CORRECTING"; phase["focus_field"] = invalid["field"]
                return phase, record, _issue_say(record, invalid["field"], invalid["reason"]), issues
            phase["prompted_field"] = None
            phase, say, issues = _read_or_prompt(record, phase, now)
            return phase, record, say, issues
        hi, _ = missing_prompt(target)
        return phase, record, hi, []

    if UNDO.search(utterance):
        if phase["history"]:
            record = phase["history"].pop()
            phase, say, issues = _read_or_prompt(record, phase, now)
            return phase, record, "Последнее изменение отменено. " + say, issues
        return phase, record, "Отменять пока нечего.", []

    if REPEAT.search(utterance):
        hi, _ = readback(record)
        return phase, record, hi, validate_record(record, now)

    if YES.search(utterance):
        mark_confirmed(record)
        issues = validate_record(record, now)
        phase, say, issues = _read_or_prompt(record, phase, now)
        if phase["phase"] == "REVIEW":
            say = "सभी सुनी गई जानकारी की पुष्टि हुई। सहेजने के लिए ‘save’ कहें। " + say
        return phase, record, say, issues

    if SAVE.search(utterance):
        issues = validate_record(record, now)
        blocked = missing_fields(record, include_check=True)
        if blocked:
            first = blocked[0]
            if _entry(record, first).get("status") == "check":
                reason = _entry(record, first).get("reason", "इस जानकारी को दोबारा जांचें")
                phase["phase"] = "CORRECTING"; phase["focus_field"] = first
                return phase, record, _issue_say(record, first, reason), issues
            phase["phase"] = "MISSING_PROMPT"; phase["prompted_field"] = first; phase["focus_field"] = first
            return phase, record, missing_prompt(first)[0], issues
        phase["phase"] = "DONE"
        return phase, record, "रिकॉर्ड तैयार है। इसे आज की सूची में सहेजें या निर्यात करें।", issues

    has_field_cue = any(re.search(cue, utterance, re.I) for key, cue in FIELD_CUES.items() if key != "name")
    if NO.search(utterance) and not re.search(r"\d", utterance) and not find_numbers(utterance) and not has_field_cue:
        phase["phase"] = "CORRECTING"; phase["focus_field"] = None
        return phase, record, "कौन सा फ़ील्ड गलत है? उसका नाम और सही मान बताएं।", []

    # Spoken swap: the current field context determines which of the paired values to replace.
    numbers = find_numbers(utterance)
    focus = phase.get("focus_field")
    if focus and len(numbers) >= 2 and re.search(r"nahi|nahin|नहीं", utterance, re.I):
        if focus == "next_visit_date":
            correction = re.split(r"\b(?:nahi|nahin)\b|नहीं", utterance, flags=re.I)[-1]
            replacement_item = extract_fields("next meeting " + correction, now)[focus]
            if replacement_item.get("value") is None:
                return phase, record, "अगली मुलाक़ात की सही तारीख दिन और महीना बताएं।", []
        else:
            replacement = numbers[-1][0]
            if focus in ("weight_kg", "haemoglobin_g_dl"):
                replacement = float(replacement)
            else:
                replacement = int(replacement)
            replacement_item = {"value": replacement, "status": "heard", "source": utterance, "reason": ""}
        phase["history"].append(copy.deepcopy(record))
        record[focus] = copy.deepcopy(replacement_item)
        issues = validate_record(record, now)
        invalid = next((it for it in issues if it["field"] == focus), None)
        if invalid:
            return phase, record, _issue_say(record, focus, invalid["reason"]), issues
        phase, say, issues = _read_or_prompt(record, phase, now)
        return phase, record, say, issues

    if phase_name == "CORRECTING" and focus == "next_visit_date":
        replacement_item = extract_fields("next visit " + utterance, now)[focus]
        if replacement_item.get("value") is not None:
            phase["history"].append(copy.deepcopy(record))
            record[focus] = copy.deepcopy(replacement_item)
            issues = validate_record(record, now)
            invalid = next((it for it in issues if it["field"] == focus), None)
            if invalid:
                return phase, record, _issue_say(record, focus, invalid["reason"]), issues
            phase, say, issues = _read_or_prompt(record, phase, now)
            return phase, record, say, issues

    extracted = extract_fields(utterance, now)
    changed = [key for key in REQUIRED_FIELDS if extracted.get(key, {}).get("status") == "heard"]
    if phase_name == "CORRECTING" and not re.search(r"\b(?:name|naam)\b|नाम", utterance, re.I):
        changed = [key for key in changed if key != "name"]
    if changed:
        phase["history"].append(copy.deepcopy(record))
        _merge(record, extracted)
        issues = validate_record(record, now)
        invalid = next((it for it in issues if it["field"] in changed), None)
        if invalid:
            phase["phase"] = "CORRECTING"; phase["focus_field"] = invalid["field"]
            return phase, record, _issue_say(record, invalid["field"], invalid["reason"]), issues
        phase["focus_field"] = changed[-1]
        phase, say, issues = _read_or_prompt(record, phase, now)
        return phase, record, say, issues

    if phase_name == "CORRECTING":
        matched = next((field for field, cue in FIELD_CUES.items() if re.search(cue, utterance, re.I)), None)
        if matched:
            phase["focus_field"] = matched
            prompt = missing_prompt(matched)[0]
            return phase, record, prompt, []
    return phase, record, "कृपया सही मान बताएं, या ‘दोबारा’ कहें।", []


# Public alias aligned with the project brief's pure-function wording.
turn = dialogue_turn
