import json
from datetime import date
from pathlib import Path
import pytest
from backend.extractor import extract_fields

TODAY = date(2026, 11, 29)
NOTES = json.loads((Path(__file__).parents[1] / "data" / "sample_notes.json").read_text(encoding="utf-8"))
COMPARE_FIELDS = ["name","age_years","months_pregnant","bp_systolic","bp_diastolic","weight_kg","haemoglobin_g_dl","iron_tablets_given","next_visit_date","danger_signs"]

@pytest.mark.parametrize("note", NOTES, ids=lambda note: note["id"])
def test_every_synthetic_note_matches_ground_truth(note):
    actual = extract_fields(note["transcript"], TODAY)
    for key in COMPARE_FIELDS:
        assert actual[key]["value"] == note["ground_truth"].get(key), f"{note['id']} field={key} source={actual[key].get('source')}"
    for key in COMPARE_FIELDS:
        if actual[key]["value"] is not None and key != "danger_signs":
            assert actual[key]["source"], f"missing evidence span for {note['id']}:{key}"

def test_second_demo_requires_haemoglobin():
    note=next(item for item in NOTES if item["id"]=="demo-2")
    actual=extract_fields(note["transcript"],TODAY)
    assert actual["haemoglobin_g_dl"]["status"]=="missing"
    assert actual["haemoglobin_g_dl"]["value"] is None

def test_danger_signs_are_neutral_labels():
    note=next(item for item in NOTES if item["id"]=="demo-3")
    signs = extract_fields(note["transcript"],TODAY)["danger_signs"]
    assert signs["value"]==["severe headache","swelling of face/hands"]
    assert signs["source"] == "सिर दर्द"
    assert signs["source_spans"] == ["सिर दर्द", "सूजन"]

def test_day_only_date_equal_to_today_rolls_forward():
    actual = extract_fields("agli mulaqat 29 tarikh ko", TODAY)
    assert actual["next_visit_date"]["value"] == "2026-12-29"

@pytest.mark.parametrize("cue,reading", [
    ("blood pressure", "120 over 80"),
    ("B.P.", "एक सौ बीस बाय अस्सी"),
    ("बीपी", "120 baye 80"),
    ("रक्तचाप", "१२०/८०"),
    ("ब्लड प्रेशर", "120 slash 80"),
])
def test_blood_pressure_spoken_variants(cue, reading):
    actual = extract_fields(f"Sita age 25 years, {cue} {reading}, weight 55 kg", TODAY)
    assert actual["bp_systolic"]["value"] == 120
    assert actual["bp_diastolic"]["value"] == 80
    assert actual["bp_systolic"]["source_span"] == f"{cue} {reading}"

@pytest.mark.parametrize("phrase", [
    "blood pressure systolic 120 and diastolic 80",
    "BP systolic 120 and BP diastolic 80",
    "systolic BP 120 and diastolic BP 80",
    "BP systol 120 and BP diastol 80",
    "blood pressure 120 systolic and 80 diastolic",
    "बीपी ऊपर 120 और नीचे 80",
    "बीपी ऊपर की संख्या 120, नीचे की संख्या 80",
    "BP upar 120 aur neeche 80",
])
def test_blood_pressure_separately_labeled_values(phrase):
    actual = extract_fields(phrase, TODAY)
    assert actual["bp_systolic"]["value"] == 120
    assert actual["bp_diastolic"]["value"] == 80
    assert actual["bp_systolic"]["source"]
    assert actual["bp_diastolic"]["source"]


def test_bp_without_a_pair_does_not_capture_next_field_numbers():
    actual = extract_fields("Sita age 25 years, blood pressure normal, weight 55 kg, Hb 9", TODAY)
    assert actual["bp_systolic"]["value"] is None
    assert actual["bp_diastolic"]["value"] is None


def test_labeled_systolic_does_not_capture_weight_as_diastolic():
    actual = extract_fields("Sita, blood pressure systolic 120, weight 55 kg", TODAY)
    assert actual["bp_systolic"]["value"] == 120
    assert actual["bp_diastolic"]["value"] is None
    assert actual["weight_kg"]["value"] == 55.0

def test_name_label_and_full_english_visit_note_fill_separate_fields():
    actual = extract_fields(
        "Name Sunita age 26 years, 5 months pregnant, blood pressure is 120 over 80, "
        "weight 55 kg, hemoglobin 9.5, iron given, next visit tomorrow",
        TODAY,
    )
    expected = {
        "name": "Sunita", "age_years": 26, "months_pregnant": 5,
        "bp_systolic": 120, "bp_diastolic": 80, "weight_kg": 55.0,
        "haemoglobin_g_dl": 9.5, "iron_tablets_given": True, "next_visit_date": "2026-11-30",
    }
    assert {field: actual[field]["value"] for field in expected} == expected

@pytest.mark.parametrize("phrase,expected", [
    ("next meeting tomorrow", "2026-11-30"),
    ("next meeting next week", "2026-12-06"),
    ("next meeting on 5th December", "2026-12-05"),
    ("next meeting date December 5", "2026-12-05"),
    ("next meeting date is five December", "2026-12-05"),
    ("अगली मीटिंग की तारीख पाँच दिसंबर", "2026-12-05"),
    ("अगली मुलाकात पांच दिसंबर", "2026-12-05"),
    ("next meeting date 05/12/2026", "2026-12-05"),
    ("next meeting 15th", "2026-12-15"),
])
def test_next_meeting_dates(phrase, expected):
    actual = extract_fields(phrase, TODAY)
    assert actual["next_visit_date"]["value"] == expected
    assert actual["name"]["value"] is None

def test_word_inside_name_does_not_become_tomorrow_date():
    actual = extract_fields("Kalpana, 25 saal", TODAY)
    assert actual["name"]["value"] == "Kalpana"
    assert actual["next_visit_date"]["value"] is None

def test_natural_hinglish_sentence_recognizes_common_month_bp_and_weight_words():
    actual = extract_fields(
        "Geeta ji 30 saal ka hai chhathe mahine mein hai, blood pressure ek sau chaalis by nabbe, wajan sattar kilo",
        TODAY,
    )
    assert actual["name"]["value"] == "Geeta"
    assert actual["months_pregnant"]["value"] == 6
    assert actual["bp_systolic"]["value"] == 140
    assert actual["bp_diastolic"]["value"] == 90
    assert actual["weight_kg"]["value"] == 70.0

def test_devanagari_ordinal_form_chhathe_is_month_six():
    actual = extract_fields("Geeta 30 saal छठे महीने में है", TODAY)
    assert actual["months_pregnant"]["value"] == 6


@pytest.mark.parametrize("phrase", [
    "goli nahi di",
    "goliyan nahi di",
    "गोली नहीं दी",
    "गोलियां नहीं दीं",
])
def test_negated_iron_tablet_phrases_are_false(phrase):
    actual = extract_fields(f"Sita 25 saal, {phrase}", TODAY)
    assert actual["iron_tablets_given"]["value"] is False


@pytest.mark.parametrize("phrase", ["aaj mausam accha hai", "आज मौसम अच्छा है", "nahi paanch mahine", "age 25", "Asha 2"])
def test_unlabelled_noise_or_field_answers_are_not_names(phrase):
    assert extract_fields(phrase, TODAY)["name"]["value"] is None


def test_short_name_only_utterance_remains_accepted():
    assert extract_fields("Asha Devi", TODAY)["name"]["value"] == "Asha Devi"


@pytest.mark.parametrize("phrase", ["nahi mahina paanch hai", "mahina paanch"])
def test_month_number_after_month_word_is_extracted(phrase):
    assert extract_fields(phrase, TODAY)["months_pregnant"]["value"] == 5


@pytest.mark.parametrize("phrase,sign", [
    ("sujan", "swelling of face/hands"), ("soojan", "swelling of face/hands"),
    ("sujhan", "swelling of face/hands"), ("सुजन", "swelling of face/hands"),
    ("सूजन", "swelling of face/hands"), ("pairon mein sujan", "swelling of face/hands"),
    ("chehre pe sujan", "swelling of face/hands"), ("haath mein sujan", "swelling of face/hands"),
    ("पैरों में सूजन", "swelling of face/hands"),
    ("khoon aana", "heavy bleeding"), ("bleeding", "heavy bleeding"),
    ("bleeding ho rahi hai", "heavy bleeding"), ("khoon beh raha hai", "heavy bleeding"),
    ("khoon ja raha hai", "heavy bleeding"), ("ज़्यादा खून", "heavy bleeding"),
    ("खून बह रहा है", "heavy bleeding"), ("ब्लीडिंग", "heavy bleeding"),
    ("sir dard", "severe headache"), ("sar dard", "severe headache"),
    ("tez sir dard", "severe headache"), ("सिर दर्द", "severe headache"), ("सर दर्द", "severe headache"),
    ("dhundhla dikhna", "blurred vision"), ("dhundhla dikh raha hai", "blurred vision"),
    ("nazar dhundhli", "blurred vision"), ("धुंधला दिख रहा है", "blurred vision"),
    ("आँखों के आगे अंधेरा", "blurred vision"),
    ("bukhar", "fever"), ("bukhaar", "fever"), ("बुखार", "fever"), ("tez bukhar", "fever"),
    ("bachche ki hilchal kam", "reduced baby movement"),
    ("bachche ki halchal kam", "reduced baby movement"),
    ("baby movement kam", "reduced baby movement"),
    ("बच्चे की हलचल कम", "reduced baby movement"), ("बच्चा हिल नहीं रहा", "reduced baby movement"),
])
def test_common_danger_sign_variants_are_flagged(phrase, sign):
    assert sign in extract_fields(phrase, TODAY)["danger_signs"]["value"]


@pytest.mark.parametrize("phrase", ["bukhar nahi hai", "sujan nahi hai", "सूजन नहीं है"])
def test_negated_danger_signs_are_not_flagged(phrase):
    value = extract_fields(phrase, TODAY)["danger_signs"]["value"]
    assert value is None or value == []


@pytest.mark.parametrize("phrase,month", [
    ("tisra mahina", 3), ("paanch mahine", 5), ("pehla mahina", 1),
    ("pahla mahina", 1), ("dusra mahina", 2), ("chauth mahina", 4),
    ("panchwa mahina", 5), ("chatha mahina", 6), ("chhata mahina", 6),
    ("chhatwa mahina", 6), ("satwa mahina", 7), ("saatwa mahina", 7),
    ("athva mahina", 8), ("aathwa mahina", 8), ("navva mahina", 9),
    ("नौवाँ महीना", 9),
])
def test_month_ordinal_spelling_variants(phrase, month):
    assert extract_fields(phrase, TODAY)["months_pregnant"]["value"] == month


@pytest.mark.parametrize("phrase,systolic,diastolic", [
    ("BP 110 70", 110, 70),
    ("BP ऊपर 120 नीचे 80", 120, 80),
    ("BP One ten by seventy", 110, 70),
    ("BP hundred twenty over eighty", 120, 80),
])
def test_bp_parser_handles_dropped_separator_and_english_words(phrase, systolic, diastolic):
    actual = extract_fields(phrase, TODAY)
    assert actual["bp_systolic"]["value"] == systolic
    assert actual["bp_diastolic"]["value"] == diastolic


def test_hb_saade_das_is_ten_point_five():
    assert extract_fields("Hb saade das", TODAY)["haemoglobin_g_dl"]["value"] == 10.5


def test_calcium_pill_is_not_recorded_as_iron():
    assert extract_fields("Calcium ki goli di", TODAY)["iron_tablets_given"]["value"] is None


def test_three_weeks_after_visit_is_not_a_day_of_month():
    actual = extract_fields("Next visit 3 hafte baad", TODAY)
    assert actual["next_visit_date"]["value"] == "2026-12-20"


@pytest.mark.parametrize("phrase,sign", [
    ("Daura pada", "seizure"), ("Pani toot gaya", "water breaking"),
    ("दौरा पड़ा", "seizure"), ("पानी टूट गया", "water breaking"),
])
def test_seizure_and_water_breaking_are_neutral_follow_up_flags(phrase, sign):
    assert sign in extract_fields(phrase, TODAY)["danger_signs"]["value"]


def test_casual_repeated_greeting_is_not_a_name():
    assert extract_fields("hello hello testing", TODAY)["name"]["value"] is None


def test_name_after_visit_filler_is_captured():
    assert extract_fields("aaj ki visit mein Mamta", TODAY)["name"]["value"] == "Mamta"


def test_digit_point_hb_and_weight_keep_integer_part():
    actual = extract_fields(
        "Pinky 19 saal 3 mahina BP 100 60 weight 44 kilo Hb 9 point 5 IFA di", TODAY
    )
    assert actual["haemoglobin_g_dl"]["value"] == 9.5
    assert actual["weight_kg"]["value"] == 44.0
    assert extract_fields("weight 52 point 5 kilo", TODAY)["weight_kg"]["value"] == 52.5
    assert extract_fields("hemoglobin 10 point 2", TODAY)["haemoglobin_g_dl"]["value"] == 10.2


@pytest.mark.parametrize("phrase,systolic,diastolic", [
    ("BP one twenty over eighty", 120, 80),
    ("BP one ten by seventy", 110, 70),
    ("BP one thirty five over eighty", 135, 80),
    ("BP hundred twenty over eighty", 120, 80),
])
def test_english_hundred_style_bp_numbers(phrase, systolic, diastolic):
    actual = extract_fields(phrase, TODAY)
    assert actual["bp_systolic"]["value"] == systolic
    assert actual["bp_diastolic"]["value"] == diastolic


def test_english_convulsion_is_flagged_as_seizure():
    phrase = "Mala 28 saal 6 mahina BP 120/80 weight 58 kilo hemoglobin 11 iron ki goli di convulsion"
    assert "seizure" in extract_fields(phrase, TODAY)["danger_signs"]["value"]


@pytest.mark.parametrize("phrase", ["convulsion nahi hai", "fits nahi hai", "seizure nahi hai"])
def test_negated_english_seizure_terms_are_not_flagged(phrase):
    value = extract_fields(phrase, TODAY)["danger_signs"]["value"]
    assert value is None or value == []
