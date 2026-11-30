"""Read-back phrasing for audible confirmation and visible Roman-script support."""
from __future__ import annotations
from datetime import date
import math
from typing import Any
from backend.numbers_hi import number_to_hindi, _HINDI_0_99, _ROMAN_ALIASES

_ROMAN_HI = {word: _ROMAN_ALIASES.get(index, (word,))[0] for index, word in enumerate(_HINDI_0_99)}
_ROMAN_HI.update({"सौ": "sau", "पॉइंट": "point"})


def _entry(record: dict[str, Any], key: str) -> dict[str, Any]:
    item = record.get(key, {})
    return item if isinstance(item, dict) else {"value": item}


def _romanize_number(value: Any) -> str:
    return " ".join(_ROMAN_HI.get(part, part) for part in number_to_hindi(value).split())


def readback(record: dict[str, Any]) -> tuple[str, str]:
    """Build matching Devanagari speech and Roman-script display variants."""
    hi_parts: list[str] = []
    ro_parts: list[str] = []
    name = _entry(record, "name").get("value")
    age = _entry(record, "age_years").get("value")
    months = _entry(record, "months_pregnant").get("value")
    systolic = _entry(record, "bp_systolic").get("value")
    diastolic = _entry(record, "bp_diastolic").get("value")
    weight = _entry(record, "weight_kg").get("value")
    hb = _entry(record, "haemoglobin_g_dl").get("value")
    iron = _entry(record, "iron_tablets_given").get("value")
    visit = _entry(record, "next_visit_date").get("value")
    if name:
        hi_parts.append(f"नाम {name}"); ro_parts.append(f"naam {name}")
    if age is not None:
        hi_parts.append(f"उम्र {number_to_hindi(age)} साल"); ro_parts.append(f"umar {_romanize_number(age)} saal")
    if months is not None:
        hi_parts.append(f"गर्भ के {number_to_hindi(months)} महीने"); ro_parts.append(f"garbh ke {_romanize_number(months)} mahine")
    if systolic is not None and diastolic is not None:
        hi_parts.append(f"बीपी {number_to_hindi(systolic)} बटा {number_to_hindi(diastolic)}")
        ro_parts.append(f"BP {_romanize_number(systolic)} bata {_romanize_number(diastolic)}")
    if weight is not None:
        hi_parts.append(f"वज़न {number_to_hindi(weight)} किलो"); ro_parts.append(f"wazan {_romanize_number(weight)} kilo")
    if hb is not None:
        hi_parts.append(f"हीमोग्लोबिन {number_to_hindi(hb)}"); ro_parts.append(f"hemoglobin {_romanize_number(hb)}")
    if iron is not None:
        hi_parts.append(f"आयरन की गोलियां {'दीं' if iron else 'नहीं दीं'}")
        ro_parts.append(f"iron ki goliyan {'di' if iron else 'nahi di'}")
    if visit:
        try:
            parsed = date.fromisoformat(str(visit))
            day_hi = number_to_hindi(parsed.day)
            month_hi = ["", "जनवरी", "फ़रवरी", "मार्च", "अप्रैल", "मई", "जून", "जुलाई", "अगस्त", "सितंबर", "अक्टूबर", "नवंबर", "दिसंबर"][parsed.month]
            month_ro = ["", "January", "February", "March", "April", "May", "June", "July", "August", "September", "October", "November", "December"][parsed.month]
            hi_parts.append(f"अगली मुलाक़ात {day_hi} {month_hi}")
            ro_parts.append(f"agli mulaqat {_romanize_number(parsed.day)} {month_ro}")
        except (ValueError, IndexError):
            hi_parts.append("अगली मुलाक़ात की तारीख दर्ज है"); ro_parts.append("agli mulaqat ki date darj hai")
    hi = ", ".join(hi_parts) + ("। सही है?" if hi_parts else "कृपया बताई गई जानकारी दोबारा सुनें।")
    roman = ", ".join(ro_parts) + (". Sahi hai?" if ro_parts else "Kripya batayi gayi jaankari dobara sunein.")
    return hi, roman


PROMPTS_HI = {
    "name": "नाम नहीं बताया। नाम बताइए या दोबारा बोलें।", "age_years": "उम्र नहीं बताई। कितने साल?",
    "months_pregnant": "गर्भ के महीने नहीं बताए। कितने महीने?",
    "bp_systolic": "ब्लड प्रेशर नहीं बताया। ऊपर और नीचे की संख्या बताएं।",
    "bp_diastolic": "ब्लड प्रेशर की नीचे वाली संख्या नहीं बताई। कितनी है?",
    "weight_kg": "वज़न नहीं बताया। कितने किलो?", "haemoglobin_g_dl": "हीमोग्लोबिन नहीं बताया। कितना है?",
    "iron_tablets_given": "आयरन की गोली दी या नहीं दी?", "next_visit_date": "अगली मुलाक़ात की तारीख नहीं बताई। कब है?",
}
PROMPTS_ROMAN = {
    "name": "Naam nahi bataya. Naam batayein ya dobara bolein.", "age_years": "Umar nahi batayi. Kitne saal?",
    "months_pregnant": "Garbh ke mahine nahi bataye. Kitne mahine?",
    "bp_systolic": "Blood pressure nahi bataya. Upar aur neeche ki sankhya batayein.",
    "bp_diastolic": "Blood pressure ki neeche wali sankhya nahi batayi. Kitni hai?",
    "weight_kg": "Wazan nahi bataya. Kitne kilo?", "haemoglobin_g_dl": "Hemoglobin nahi bataya. Kitna hai?",
    "iron_tablets_given": "Iron ki goli di ya nahi di?", "next_visit_date": "Agli mulaqat ki tareekh nahi batayi. Kab hai?",
}


def missing_prompt(field: str) -> tuple[str, str]:
    return PROMPTS_HI.get(field, "कृपया यह जानकारी बताएं।"), PROMPTS_ROMAN.get(field, "Kripya yeh jaankari batayein.")


_NUMERIC_ISSUE_LABELS = {
    "age_years": ("उम्र", "साल", "umar", "saal", "लगती"),
    "months_pregnant": ("गर्भ के महीने की संख्या", "", "garbh ke mahine ki sankhya", "", "लगती"),
    "bp_systolic": ("बीपी ऊपर की संख्या", "", "BP upar ki sankhya", "", "लगती"),
    "bp_diastolic": ("बीपी नीचे की संख्या", "", "BP neeche ki sankhya", "", "लगती"),
    "weight_kg": ("वज़न", "किलो", "wazan", "kilo", "लगता"),
    "haemoglobin_g_dl": ("हीमोग्लोबिन", "", "hemoglobin", "", "लगता"),
}


def issue_prompt(reason: str, field: str | None = None, value: Any = None) -> tuple[str, str]:
    clean = reason.strip().rstrip(".")
    if field in _NUMERIC_ISSUE_LABELS:
        if "BP systolic must be greater than diastolic" in reason:
            return (
                "बीपी की ऊपर की संख्या नीचे की संख्या से बड़ी होनी चाहिए। कृपया दोबारा बताएं।",
                "BP ki upar ki sankhya neeche ki sankhya se badi honi chahiye. Kripya dobara batayein.",
            )
        label_hi, unit_hi, label_roman, unit_roman, verb_hi = _NUMERIC_ISSUE_LABELS[field]
        try:
            numeric = float(value)
            rendered = f"{numeric:g}" if math.isfinite(numeric) else None
        except (TypeError, ValueError):
            rendered = None
        if rendered is None:
            return (
                f"{label_hi} की संख्या सही नहीं लगती। कृपया दोबारा बताएं।",
                f"{label_roman} ki sankhya sahi nahi lagti. Kripya dobara batayein.",
            )
        unit_hi = f" {unit_hi}" if unit_hi else ""
        unit_roman = f" {unit_roman}" if unit_roman else ""
        return (
            f"{label_hi} {rendered}{unit_hi} सही नहीं {verb_hi}। कृपया दोबारा बताएं।",
            f"{label_roman} {rendered}{unit_roman} sahi nahi lagta. Kripya dobara batayein.",
        )
    return f"{clean}। कृपया दोबारा बताएं।", f"{clean}. Kripya dobara batayein."
