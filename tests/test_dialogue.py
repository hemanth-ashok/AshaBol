import json
from datetime import date
from pathlib import Path
import pytest
from backend.dialogue import dialogue_turn
from backend.extractor import extract_fields
from backend.schemas import FIELD_ORDER, empty_record

TODAY=date(2026,11,29)
NOTES=json.loads((Path(__file__).parents[1]/"data"/"sample_notes.json").read_text(encoding="utf-8"))

def note(id): return next(item for item in NOTES if item["id"]==id)


def complete_record():
    record = empty_record()
    values = {
        "name": "Sita Devi", "age_years": 25, "months_pregnant": 6,
        "bp_systolic": 120, "bp_diastolic": 80, "weight_kg": 55.0,
        "haemoglobin_g_dl": 9.5, "iron_tablets_given": False,
        "next_visit_date": "2026-12-15",
    }
    for key, value in values.items():
        record[key] = {"value": value, "status": "heard", "source": "test", "reason": ""}
    record["danger_signs"] = {"value": ["fever"], "status": "heard", "source": "test", "reason": ""}
    return record

def test_complete_sample_readback_and_confirm():
    state,record,say,issues=dialogue_turn("LISTENING",empty_record(),note("demo-1")["transcript"],TODAY)
    assert state["phase"]=="REVIEW" and not issues
    assert "एक सौ दस" in say and "पचपन" not in say
    state,record,say,issues=dialogue_turn(state,record,"haan",TODAY)
    assert all(record[key]["status"]=="confirmed" for key in ("name","age_years","months_pregnant","bp_systolic","weight_kg","haemoglobin_g_dl","iron_tablets_given","next_visit_date"))
    state,record,say,issues=dialogue_turn(state,record,"save",TODAY)
    assert state["phase"]=="DONE"

def test_undo_restores_record_before_initial_extraction():
    state,record,_,_=dialogue_turn("LISTENING",empty_record(),note("demo-1")["transcript"],TODAY)
    assert record["name"]["value"] == "Sunita Devi"
    state,record,say,_=dialogue_turn(state,record,"undo",TODAY)
    assert record["name"]["value"] is None
    assert state["phase"] == "MISSING_PROMPT"
    assert "वापस" in say

def test_reject_asks_which_field():
    state,record,_,_=dialogue_turn("LISTENING",empty_record(),note("demo-1")["transcript"],TODAY)
    state,record,say,_=dialogue_turn(state,record,"nahi",TODAY)
    assert state["phase"]=="CORRECTING" and "कौन सा" in say

def test_demo_four_swap_correction_and_undo():
    state,record,say,issues=dialogue_turn("LISTENING",empty_record(),note("demo-4")["transcript"],TODAY)
    assert state["phase"]=="CORRECTING" and record["bp_diastolic"]["status"]=="check"
    state,record,say,issues=dialogue_turn(state,record,"nahi 700 nahi 70",TODAY)
    assert record["bp_diastolic"]["value"]==70
    assert record["bp_diastolic"]["status"]!="check"
    state,record,say,issues=dialogue_turn(state,record,"undo",TODAY)
    assert record["bp_diastolic"]["value"]==700
    assert record["bp_diastolic"]["status"]=="check"

def test_demo_four_swap_revalidates_bp_pair_then_confirms_and_saves():
    state,record,_,_=dialogue_turn("LISTENING",empty_record(),note("demo-4")["transcript"],TODAY)
    state,record,_,issues=dialogue_turn(state,record,"nahi 700 nahi 70",TODAY)
    assert record["bp_systolic"]["value"]==110
    assert record["bp_diastolic"]["value"]==70
    assert record["bp_systolic"]["status"]!="check"
    assert record["bp_diastolic"]["status"]!="check"
    assert not any(issue["field"].startswith("bp_") for issue in issues)
    assert state["phase"]=="REVIEW"
    state,record,_,_=dialogue_turn(state,record,"haan",TODAY)
    state,record,_,_=dialogue_turn(state,record,"save",TODAY)
    assert state["phase"]=="DONE"

def test_missing_prompt_order_and_answer_is_for_prompted_field():
    state,record,say,_=dialogue_turn("LISTENING",empty_record(),"Sunita Devi",TODAY)
    assert state["phase"]=="MISSING_PROMPT" and state["prompted_field"]=="age_years"
    state,record,say,_=dialogue_turn(state,record,"24 saal",TODAY)
    assert record["age_years"]["value"]==24
    assert state["prompted_field"]=="months_pregnant"


@pytest.mark.parametrize("answer", ["120 over 80", "systolic 120 and diastolic 80"])
def test_bp_pair_answer_to_systolic_prompt_fills_both_values(answer):
    record = complete_record()
    for field in ("bp_systolic", "bp_diastolic"):
        record[field] = {"value": None, "status": "missing", "source": "", "reason": ""}
    state = {"phase": "MISSING_PROMPT", "prompted_field": "bp_systolic", "focus_field": "bp_systolic"}

    state, record, _, issues = dialogue_turn(state, record, answer, TODAY)

    assert record["bp_systolic"]["value"] == 120
    assert record["bp_diastolic"]["value"] == 80
    assert not any(issue["field"].startswith("bp_") for issue in issues)
    assert state["phase"] == "REVIEW"


def test_single_numbers_answer_focused_systolic_then_diastolic_prompts():
    record = complete_record()
    for field in ("bp_systolic", "bp_diastolic"):
        record[field] = {"value": None, "status": "missing", "source": "", "reason": ""}
    state = {"phase": "MISSING_PROMPT", "prompted_field": "bp_systolic", "focus_field": "bp_systolic"}

    state, record, _, _ = dialogue_turn(state, record, "120", TODAY)
    assert record["bp_systolic"]["value"] == 120
    assert record["bp_diastolic"]["value"] is None
    assert state["phase"] == "MISSING_PROMPT"
    assert state["prompted_field"] == "bp_diastolic"

    state, record, _, issues = dialogue_turn(state, record, "80", TODAY)
    assert record["bp_diastolic"]["value"] == 80
    assert not any(issue["field"].startswith("bp_") for issue in issues)
    assert state["phase"] == "REVIEW"


def test_invalid_component_in_prompted_bp_pair_gets_its_own_correction_focus():
    record = complete_record()
    for field in ("bp_systolic", "bp_diastolic"):
        record[field] = {"value": None, "status": "missing", "source": "", "reason": ""}
    state = {"phase": "MISSING_PROMPT", "prompted_field": "bp_systolic", "focus_field": "bp_systolic"}

    state, record, say_hi, issues = dialogue_turn(state, record, "120 over 700", TODAY)

    assert record["bp_systolic"]["value"] == 120
    assert record["bp_diastolic"]["value"] == 700
    assert state["phase"] == "CORRECTING"
    assert state["focus_field"] == "bp_diastolic"
    assert any(issue["field"] == "bp_diastolic" for issue in issues)
    assert "बीपी नीचे की संख्या 700" in say_hi


def test_save_blocked_when_required_values_missing():
    state,record,say,_=dialogue_turn("LISTENING",empty_record(),"save",TODAY)
    assert state["phase"]=="MISSING_PROMPT"
    assert state["prompted_field"]=="name"

def test_implausible_value_keeps_check_until_corrected():
    state,record,say,issues=dialogue_turn("LISTENING",empty_record(),note("demo-4")["transcript"],TODAY)
    assert record["bp_diastolic"]["status"]=="check"
    assert any(issue["field"]=="bp_diastolic" for issue in issues)

def test_meeting_wording_corrects_next_visit_date():
    record=extract_fields(note("demo-1")["transcript"],TODAY)
    state={"phase":"CORRECTING","focus_field":"next_visit_date","history":[]}
    state,record,_,_=dialogue_turn(state,record,"next meeting date December 20",TODAY)
    assert record["next_visit_date"]["value"]=="2026-12-20"

def test_bare_month_day_correction_does_not_replace_name():
    record=extract_fields(note("demo-1")["transcript"],TODAY)
    state={"phase":"CORRECTING","focus_field":"next_visit_date","history":[]}
    state,record,_,_=dialogue_turn(state,record,"December 20",TODAY)
    assert record["next_visit_date"]["value"]=="2026-12-20"
    assert record["name"]["value"]=="Sunita Devi"

def test_bare_day_correction_uses_focused_date_field_not_name():
    record=extract_fields(note("demo-1")["transcript"],TODAY)
    state={"phase":"CORRECTING","focus_field":"next_visit_date","history":[]}
    state,record,_,_=dialogue_turn(state,record,"15th",TODAY)
    assert record["next_visit_date"]["value"]=="2026-12-15"
    assert record["name"]["value"]=="Sunita Devi"

def test_explicit_old_and_new_meeting_date_correction_uses_new_date():
    record=extract_fields(note("demo-1")["transcript"],TODAY)
    state={"phase":"CORRECTING","focus_field":"next_visit_date","history":[]}
    state,record,_,_=dialogue_turn(state,record,"nahi 5 December nahi 20 December",TODAY)
    assert record["next_visit_date"]["value"]=="2026-12-20"
    assert record["name"]["value"]=="Sunita Devi"

def test_next_meeting_selects_date_field_when_clarifying_correction():
    state,record,say,_=dialogue_turn({"phase":"CORRECTING"},empty_record(),"next meeting",TODAY)
    assert state["focus_field"]=="next_visit_date"


@pytest.mark.parametrize("confirmation", ["haan", "sahi hai", "yes", "हाँ", "सही है"])
def test_review_confirmation_marks_all_present_fields_confirmed(confirmation):
    state, record, _, issues = dialogue_turn({"phase": "REVIEW"}, complete_record(), confirmation, TODAY)
    assert state["phase"] == "REVIEW"
    assert not issues
    assert all(record[key]["status"] == "confirmed" for key in FIELD_ORDER)


def test_review_confirmation_preserves_missing_and_check_statuses():
    record = complete_record()
    record["bp_diastolic"].update(value=700, status="check", reason="original check")
    record["haemoglobin_g_dl"].update(value=None, status="missing", reason="")
    state, record, say, issues = dialogue_turn({"phase": "REVIEW"}, record, "haan", TODAY)
    assert state["phase"] == "CORRECTING"
    assert record["name"]["status"] == "confirmed"
    assert record["danger_signs"]["status"] == "confirmed"
    assert record["bp_diastolic"]["status"] == "check"
    assert record["haemoglobin_g_dl"]["status"] == "missing"
    assert issues and "700" in say


@pytest.mark.parametrize("field,value,expected", [
    ("age_years", 11, "उम्र 11 साल सही नहीं लगती"),
    ("months_pregnant", 10, "गर्भ के महीने की संख्या 10 सही नहीं लगती"),
    ("bp_systolic", 69, "बीपी ऊपर की संख्या 69 सही नहीं लगती"),
    ("bp_diastolic", 700, "बीपी नीचे की संख्या 700 सही नहीं लगती"),
    ("weight_kg", 29, "वज़न 29 किलो सही नहीं लगता"),
    ("haemoglobin_g_dl", 2.9, "हीमोग्लोबिन 2.9 सही नहीं लगता"),
])
def test_out_of_range_numeric_fields_use_hindi_speech_and_english_issues(field, value, expected):
    record = complete_record()
    record[field]["value"] = value
    if field == "bp_systolic":
        record["bp_diastolic"]["value"] = 40
    state, record, say_hi, issues = dialogue_turn({"phase": "REVIEW"}, record, "haan", TODAY)
    issue = next(issue for issue in issues if issue["field"] == field)
    assert state["phase"] == "CORRECTING"
    assert expected in say_hi
    assert "outside" in issue["reason"]
    assert issue["reason"] not in say_hi


def test_bp_pair_issue_uses_hindi_spoken_prompt():
    record = complete_record()
    record["bp_systolic"]["value"] = 110
    record["bp_diastolic"]["value"] = 110
    state, _, say_hi, issues = dialogue_turn({"phase": "REVIEW"}, record, "yes", TODAY)
    assert state["phase"] == "CORRECTING"
    assert "बीपी की ऊपर की संख्या नीचे की संख्या से बड़ी होनी चाहिए" in say_hi
    assert "greater than diastolic" in issues[0]["reason"]


@pytest.mark.parametrize("field,value,expected_phase", [
    ("bp_diastolic", 700, "CORRECTING"),
    ("haemoglobin_g_dl", None, "MISSING_PROMPT"),
])
def test_save_remains_blocked_for_check_or_missing_fields(field, value, expected_phase):
    record = complete_record()
    record[field]["value"] = value
    if value is None:
        record[field]["status"] = "missing"
    state, _, _, _ = dialogue_turn({"phase": "REVIEW"}, record, "save", TODAY)
    assert state["phase"] == expected_phase
    assert state["phase"] != "DONE"


@pytest.mark.parametrize("utterance,field,value", [
    ("nahi paanch mahine", "months_pregnant", 5),
    ("nahi mahina paanch hai", "months_pregnant", 5),
    ("nahi months 5", "months_pregnant", 5),
    ("nahi hemoglobin 12", "haemoglobin_g_dl", 12.0),
    ("nahi age 25", "age_years", 25),
    ("nahi umar paccheis saal", "age_years", 25),
    ("nahi paanchva mahina", "months_pregnant", 5),
    ("nahi garbh ke paanch mahine", "months_pregnant", 5),
    ("nahi weight 55 kilo", "weight_kg", 55.0),
    ("nahi wazan 55 kilo", "weight_kg", 55.0),
])
def test_review_field_correction_never_overwrites_name(utterance, field, value):
    record = complete_record()
    record["name"]["value"] = "Asha"
    state, updated, _, _ = dialogue_turn({"phase": "REVIEW"}, record, utterance, TODAY)
    assert updated[field]["value"] == value
    assert updated["name"]["value"] == "Asha"


def test_review_explicit_month_and_age_cues_choose_the_field_not_name():
    record = complete_record()
    record["name"]["value"] = "Asha"
    state, updated, _, _ = dialogue_turn({"phase": "REVIEW"}, record, "nahi mahina paanch", TODAY)
    assert updated["months_pregnant"]["value"] == 5
    assert updated["name"]["value"] == "Asha"


def test_review_bp_swap_correction_does_not_overwrite_name():
    record = complete_record()
    record["name"]["value"] = "Asha"
    record["bp_diastolic"].update(value=700, status="check")
    state = {"phase": "CORRECTING", "focus_field": "bp_diastolic", "history": []}
    _, updated, _, _ = dialogue_turn(state, record, "nahi 700 nahi 70", TODAY)
    assert updated["bp_diastolic"]["value"] == 70
    assert updated["name"]["value"] == "Asha"


def test_weather_sentence_is_not_saved_as_name_and_name_prompt_is_returned():
    state, record, say, _ = dialogue_turn("LISTENING", empty_record(), "aaj mausam accha hai", TODAY)
    assert record["name"]["value"] is None
    assert state["phase"] == "MISSING_PROMPT"
    assert "नाम बताइए" in say
