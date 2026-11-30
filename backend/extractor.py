"""Rule-based extraction for short spoken Hindi/Hinglish ANC visit notes."""
from __future__ import annotations

import re
from datetime import date, timedelta
from typing import Any
from backend.numbers_hi import find_numbers, normalize_digits
from backend.schemas import empty_record

MONTHS = {
    "january": 1, "jan": 1, "जनवरी": 1, "february": 2, "feb": 2, "फरवरी": 2,
    "march": 3, "mar": 3, "मार्च": 3, "april": 4, "apr": 4, "अप्रैल": 4,
    "may": 5, "मई": 5, "june": 6, "jun": 6, "जून": 6,
    "july": 7, "jul": 7, "जुलाई": 7, "august": 8, "aug": 8, "अगस्त": 8,
    "september": 9, "sep": 9, "सितंबर": 9, "सितम्बर": 9,
    "october": 10, "oct": 10, "अक्टूबर": 10, "november": 11, "nov": 11, "नवंबर": 11,
    "december": 12, "dec": 12, "दिसंबर": 12, "दिसम्बर": 12,
}
ORDINALS = {
    "pehla": 1, "pahla": 1, "पहला": 1, "पहली": 1, "पहले": 1,
    "doosra": 2, "dusra": 2, "दूसरा": 2, "दूसरी": 2, "दूसरे": 2,
    "teesra": 3, "tisra": 3, "तीसरा": 3, "तीसरी": 3,
    "chautha": 4, "chauth": 4, "चौथा": 4, "चौथी": 4,
    "paanchva": 5, "panchva": 5, "paanchwa": 5, "panchwa": 5,
    "पाँचवाँ": 5, "पांचवां": 5, "पाँचवा": 5, "पांचवा": 5, "पाँचवें": 5, "पांचवें": 5,
    "छठा": 6, "छठे": 6, "छठी": 6, "chhatha": 6, "chatha": 6, "chhata": 6, "chhatwa": 6,
    "chhathe": 6, "chhathey": 6, "chhatthe": 6,
    "saatva": 7, "satva": 7, "satwa": 7, "saatwa": 7, "सातवां": 7, "सातवाँ": 7, "सातवा": 7,
    "aathva": 8, "athva": 8, "aathwa": 8, "आठवां": 8, "आठवाँ": 8, "आठवा": 8,
    "naumva": 9, "naunva": 9, "nauva": 9, "navva": 9, "नौवां": 9, "नौवाँ": 9, "नौवा": 9,
}
DANGER_KEYWORDS = {
    "heavy bleeding": [r"khoon\s+aana", r"khoon\s+(?:beh|ja)\s+raha\s+hai", r"\bbleeding(?:\s+ho\s+rahi\s+hai)?\b", r"ज़्यादा\s+खून", r"ज्यादा\s+खून", r"खून\s+बह\s+रहा\s+है", r"खून\s+जा\s+रहा\s+है", r"ब्लीडिंग"],
    "severe headache": [r"tez\s+sir\s+dard", r"tez\s+sar\s+dard", r"sir\s+dard", r"sar\s+dard", r"तेज़\s+सिर\s+दर्द", r"तेज\s+सिर\s+दर्द", r"सिर\s+दर्द", r"सर\s+दर्द"],
    "blurred vision": [r"dhundhla\s+dikh(?:na|\s+raha\s+hai)", r"nazar\s+dhundhli", r"धुंधला\s+दिख(?:ना|\s+रहा\s+है)", r"आँखों\s+के\s+आगे\s+अंधेरा"],
    "swelling of face/hands": [r"\b(?:sujan|soojan|sujhan)\b", r"सुजन", r"सूजन", r"pairon\s+mein\s+sujan", r"chehre\s+pe\s+sujan", r"haath\s+mein\s+sujan", r"पैरों\s+में\s+सूजन"],
    "fever": [r"\btez\s+bukha+r\b", r"\bbukha+r\b", r"बुखार"],
    "reduced baby movement": [r"bachche\s+ki\s+(?:hilchal|halchal)\s+kam", r"baby\s+movement\s+kam", r"बच्चे\s+की\s+(?:हलचल|हिलचल)\s+कम", r"बच्चा\s+हिल\s+नहीं\s+रहा"],
    "seizure": [r"\b(?:daura\s+(?:pada|padaa|para)|mirgi\s+ka\s+daura|seizures?|convulsions?|fits)\b", r"दौरा\s+(?:पड़ा|पडा|पड़ा था)?"],
    "water breaking": [r"\b(?:pani|paani)\s+toot\s+(?:gaya|gayi)(?:\s+hai)?\b", r"\bwaters?\s+broke\b", r"पानी\s+टूट\s+गया"],
}

_BP_SYSTOLIC_LABEL = re.compile(r"\b(?:systol(?:ic)?|sys)\b|\b(?:upar|upper|top)\b|ऊपर", re.I)
_BP_DIASTOLIC_LABEL = re.compile(r"\b(?:diastol(?:ic)?|dia)\b|\b(?:neeche|lower|bottom)\b|नीचे", re.I)
_BP_ANY_LABEL = re.compile(rf"(?:{_BP_SYSTOLIC_LABEL.pattern})|(?:{_BP_DIASTOLIC_LABEL.pattern})", re.I)
_BP_CUE = re.compile(
    r"(?:(?<!\w)b\.?\s*p\.?(?!\w)|blood\s+press?ure|बी\s*पी|बीपी|ब्लड\s+प्रेशर|रक्त\s*(?:चाप|दाब))",
    re.I,
)
_BP_OTHER_FIELD = re.compile(
    r"\b(?:age|umar|months?|mahina|weight|wazan|wajan|hb|haemoglobin|hemoglobin|iron|ifa|next\s+visit|visit)\b|"
    r"उम्र|महीने|वज़न|वजन|हीमोग्लोबिन|आयरन|अगली\s+मुलाक़ात",
    re.I,
)


def _set(record: dict[str, Any], key: str, value: Any, source: str) -> None:
    record[key] = {"value": value, "status": "heard", "source": source.strip(" ,।."), "reason": ""}


def _bp_pair_numbers(text: str) -> list[tuple[int | float, str, int, int]]:
    """Find BP values without merging adjacent numeric tokens like “110 70”."""
    found = find_numbers(text)
    digit_tokens = list(re.finditer(r"(?<!\w)\d{1,3}(?:[.,]\d+)?(?!\w)", normalize_digits(text)))
    if len(digit_tokens) >= 2 and (len(found) < 2 or len(digit_tokens) > len(found)):
        values: list[tuple[int | float, str, int, int]] = []
        for match in digit_tokens:
            raw = match.group(0).replace(",", ".")
            value: int | float = float(raw) if "." in raw else int(raw)
            values.append((value, match.group(0), match.start(), match.end()))
        return values
    return found


def _bp_value_for_label(text: str, label: re.Match[str], prefer_after: bool = False) -> tuple[int | float, int, int] | None:
    """Return a nearby value around a spoken BP label without crossing fields."""
    context_start = 0
    for pattern in (_BP_ANY_LABEL, _BP_CUE, _BP_OTHER_FIELD):
        for previous in pattern.finditer(text, 0, label.start()):
            context_start = max(context_start, previous.end())
    tail_start = label.end()
    tail = text[tail_start:min(len(text), tail_start + 48)]
    boundaries = [match for pattern in (_BP_ANY_LABEL, _BP_OTHER_FIELD) if (match := pattern.search(tail))]
    if boundaries:
        tail = tail[:min(boundary.start() for boundary in boundaries)]
    numbers = find_numbers(tail)
    if prefer_after and numbers and numbers[0][2] <= 28:
        value, _, _, end = numbers[0]
        return value, label.start(), tail_start + end

    before_label = text[context_start:label.start()]
    previous_numbers = find_numbers(before_label)
    if previous_numbers:
        value, _, start, end = previous_numbers[-1]
        gap = before_label[end:]
        if len(gap) <= 10 and re.fullmatch(r"[\s\-–]*", gap):
            return value, context_start + start, label.end()

    if not numbers or numbers[0][2] > 28:
        return None
    value, _, start, end = numbers[0]
    return value, label.start(), tail_start + end


def _trim_name(value: str) -> str:
    value = re.sub(r"^(?:श्रीमती|श्री|सुश्री|smt\.?|shri|mrs\.?|ms\.?)\s+", "", value.strip(), flags=re.I)
    value = re.sub(r"\s+(?:ji|जी)$", "", value.strip(), flags=re.I)
    return re.sub(r"\s+", " ", value.strip(" ,।.;:-"))


_NON_NAME_WORDS = {
    "aaj", "mausam", "accha", "acha", "hai", "haan", "nahi", "nahin", "galat",
    "hello", "testing", "test",
    "wrong", "no", "age", "umar", "saal", "year", "years", "month", "months",
    "mahina", "mahine", "weight", "wazan", "wajan", "kilo", "bp", "hb",
    "hemoglobin", "haemoglobin", "iron", "checkup", "visit", "date", "naam", "name",
    "बताइए", "महीना", "महीने", "उम्र", "साल", "वजन", "वज़न", "हीमोग्लोबिन", "नहीं", "गलत",
    "आज", "मौसम", "अच्छा", "अच्छी", "है", "कृपया", "दोबारा", "सही",
}


def _plausible_name(value: str) -> bool:
    words = value.split()
    return 1 <= len(words) <= 3 and not re.search(r"\d", value) and not any(
        word.casefold() in _NON_NAME_WORDS for word in words
    )


def _is_negated_symptom(text: str, match: re.Match[str]) -> bool:
    following_words = re.match(r"(?:\s+[^\s,।;]+){0,4}", text[match.end():])
    following = following_words.group(0) if following_words else ""
    return bool(re.search(r"\b(?:nahi|nahin)\b|नहीं|नही", following, re.I))


def _month_number(text: str) -> tuple[int, str] | None:
    for word, value in sorted(ORDINALS.items(), key=lambda pair: -len(pair[0])):
        m = re.search(rf"(?<!\w){re.escape(word)}(?!\w)", text, re.IGNORECASE)
        if m:
            return value, m.group(0)
    patterns = [
        r"(\d{1,2})\s*(?:st|nd|rd|th)?\s*(?:mahina|mahine|maheene|month|months|महीना|महीने|महीनों)",
        r"(?:mahina|mahine|month|months|महीना|महीने)\s*(\d{1,2})(?:\s*(?:hai|है))?",
    ]
    for pattern in patterns:
        m = re.search(pattern, normalize_digits(text), re.IGNORECASE)
        if m:
            raw = m.group(1)
            return int(raw), m.group(0)
    for value, source, start, end in find_numbers(text):
        following = text[end:min(len(text), end + 18)]
        if re.match(r"\s*(?:mahina|mahine|maheene|months?|महीना|महीने|महीनों)", following, re.IGNORECASE):
            return int(value), source
        preceding = text[max(0, start - 24):start]
        if re.search(r"(?:mahina|mahine|maheene|months?|महीना|महीने|महीनों)\s*$", preceding, re.IGNORECASE):
            return int(value), source
    return None


_ENGLISH_DATE_WORDS = {
    "one": 1, "first": 1, "two": 2, "second": 2, "three": 3, "third": 3,
    "four": 4, "fourth": 4, "five": 5, "fifth": 5, "six": 6, "sixth": 6,
    "seven": 7, "seventh": 7, "eight": 8, "eighth": 8, "nine": 9, "ninth": 9,
    "ten": 10, "tenth": 10, "eleven": 11, "eleventh": 11, "twelve": 12,
    "twelfth": 12, "thirteen": 13, "thirteenth": 13, "fourteen": 14,
    "fourteenth": 14, "fifteen": 15, "fifteenth": 15, "sixteen": 16,
    "sixteenth": 16, "seventeen": 17, "seventeenth": 17, "eighteen": 18,
    "eighteenth": 18, "nineteen": 19, "nineteenth": 19, "twenty": 20,
    "twentieth": 20, "twenty one": 21, "twenty first": 21, "twenty two": 22,
    "twenty second": 22, "twenty three": 23, "twenty third": 23,
    "twenty four": 24, "twenty fourth": 24, "twenty five": 25,
    "twenty fifth": 25, "twenty six": 26, "twenty sixth": 26,
    "twenty seven": 27, "twenty seventh": 27, "twenty eight": 28,
    "twenty eighth": 28, "twenty nine": 29, "twenty ninth": 29,
    "thirty": 30, "thirtieth": 30, "thirty one": 31, "thirty first": 31,
}
_HINDI_DATE_WORDS = {"पांच": 5, "पंच": 5}
_DATE_CUE = re.compile(
    r"\b(?:next|upcoming)\s+(?:meeting|visit|appointment|check[ -]?up)\b|"
    r"\b(?:meeting|appointment|visit)\s+(?:date|on|is)\b|"
    r"\b(?:meeting|appointment|visit|check[ -]?up|date)\b|"
    r"(?:अगली|अगला|अगले)\s*(?:मुलाक़ात|मुलाकात|मीटिंग|बैठक|चेकअप)|"
    r"(?:अगली|अगला)\s*तारीख|अगले\s*(?:हफ्ते|सप्ताह)|"
    r"\b(?:agli|agle|agla|agali)\s+(?:mulaqat|meeting|visit|checkup|tareekh)\b|"
    r"\b(?:tomorrow|parson|kal|day\s+after\s+tomorrow)\b|कल|परसों",
    re.I,
)
_DATE_GAP = re.compile(
    r"[\s,;:./-]*(?:(?:on|of|the|date|is|tarikh|tareekh|tariikh|ko|ki|ka|ke|"
    r"तारीख|को|की|का|के)[\s,;:./-]*)*",
    re.I,
)


def _date_number_matches(text: str) -> list[tuple[int, int, int]]:
    """Find day numbers in numeric, Hindi/Hinglish, or English word form."""
    matches: list[tuple[int, int, int]] = []
    for match in re.finditer(r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)?(?![A-Za-z0-9])", text, re.I):
        value = int(normalize_digits(match.group(1)))
        if 1 <= value <= 31:
            matches.append((value, match.start(), match.end()))
    for value, _, start, end in find_numbers(text):
        if isinstance(value, (int, float)) and float(value).is_integer() and 1 <= int(value) <= 31:
            if not any(start < found_end and end > found_start for _, found_start, found_end in matches):
                matches.append((int(value), start, end))
    for word, value in sorted(_ENGLISH_DATE_WORDS.items(), key=lambda item: -len(item[0])):
        word_pattern = re.escape(word).replace(r"\ ", r"[\s-]+")
        for match in re.finditer(rf"(?<![A-Za-z]){word_pattern}(?![A-Za-z])", text, re.I):
            if not any(match.start() < found_end and match.end() > found_start for _, found_start, found_end in matches):
                matches.append((value, match.start(), match.end()))
    for word, value in _HINDI_DATE_WORDS.items():
        for match in re.finditer(re.escape(word), text):
            if not any(match.start() < found_end and match.end() > found_start for _, found_start, found_end in matches):
                matches.append((value, match.start(), match.end()))
    return sorted(matches, key=lambda item: item[1])


def _future_named_date(day: int, month: int, today: date, year: int | None = None) -> date | None:
    candidate_year = year or today.year
    try:
        candidate = date(candidate_year, month, day)
    except ValueError:
        return None
    if year is None and candidate < today:
        try:
            candidate = date(candidate_year + 1, month, day)
        except ValueError:
            return None
    return candidate


def _parse_visit_date(text: str, today: date) -> tuple[str, str] | None:
    for pattern, days in [
        (r"(?<![A-Za-z])(?:day\s+after\s+tomorrow|parson)(?![A-Za-z])|परसों", 2),
        (r"(?<![A-Za-z])(?:tomorrow|kal)(?![A-Za-z])|कल", 1),
    ]:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            return (today + timedelta(days=days)).isoformat(), match.group(0)

    match = re.search(r"(?<![A-Za-z])(?:next\s+week|agle\s+(?:hafte|hafta|week))(?![A-Za-z])|अगले\s+(?:हफ्ते|सप्ताह)|अगला\s+हफ्ता", text, re.I)
    if match:
        return (today + timedelta(days=7)).isoformat(), match.group(0)

    for value, source, start, end in find_numbers(text):
        week_phrase = re.match(r"\s*(?:hafte|hafta|hafton|weeks?|week)\b(?:\s*(?:baad|later))?", text[end:end + 28], re.I)
        if week_phrase and float(value).is_integer() and int(value) >= 0:
            offset_days = int(value) * 7
            return (today + timedelta(days=offset_days)).isoformat(), text[start:end + week_phrase.end()].strip()

    match = re.search(r"(?<!\d)(\d{4})-(\d{1,2})-(\d{1,2})(?!\d)", normalize_digits(text))
    if match:
        try:
            parsed = date(int(match.group(1)), int(match.group(2)), int(match.group(3)))
        except ValueError:
            return None
        return parsed.isoformat(), match.group(0)

    # In Hindi/Indian usage, numeric dates are interpreted as day/month/year.
    numeric_dates = list(re.finditer(r"(?<!\d)(\d{1,2})[/-](\d{1,2})(?:[/-](\d{2,4}))?(?!\d)", normalize_digits(text)))
    for match in numeric_dates:
        year_text = match.group(3)
        if year_text is None and not _DATE_CUE.search(text):
            continue
        day, month = int(match.group(1)), int(match.group(2))
        year = int(year_text) if year_text else None
        if year is not None and year < 100:
            year += 2000 if year < 70 else 1900
        candidate = _future_named_date(day, month, today, year)
        if candidate:
            return candidate.isoformat(), match.group(0)

    month_pattern = "|".join(sorted((re.escape(month) for month in MONTHS), key=len, reverse=True))
    month_matches = list(re.finditer(rf"(?<![A-Za-z])({month_pattern})(?![A-Za-z])", text, re.I))
    day_matches = _date_number_matches(text)
    for month_match in month_matches:
        month_text = month_match.group(1)
        month = MONTHS.get(month_text.lower(), MONTHS.get(month_text))
        if not month:
            continue
        before = [item for item in day_matches if item[2] <= month_match.start() and _DATE_GAP.fullmatch(text[item[2]:month_match.start()])]
        after = [item for item in day_matches if item[1] >= month_match.end() and _DATE_GAP.fullmatch(text[month_match.end():item[1]])]
        if before:
            day, day_start, day_end = max(before, key=lambda item: item[2])
        elif after:
            day, day_start, day_end = min(after, key=lambda item: item[1])
        else:
            continue
        date_end = max(month_match.end(), day_end)
        year_match = re.match(r"[\s,./-]*(\d{4})(?!\d)", normalize_digits(text[date_end:]))
        year = int(year_match.group(1)) if year_match else None
        if year_match:
            date_end += year_match.end()
        candidate = _future_named_date(day, month, today, year)
        if candidate:
            start = min(day_start, month_match.start())
            return candidate.isoformat(), text[start:date_end].strip(" ,।")

    # A day without a month is safe only when the speaker explicitly labels it as a date.
    match = re.search(r"(?<!\d)(\d{1,2})(?:st|nd|rd|th)?\s*(?:tarikh|tareekh|तारीख)", normalize_digits(text), re.I)
    if match:
        day = int(match.group(1))
        if 1 <= day <= 31:
            year, month = today.year, today.month
            try:
                candidate = date(year, month, day)
            except ValueError:
                return None
            if candidate <= today:
                month += 1
                if month > 12:
                    year, month = year + 1, 1
                try:
                    candidate = date(year, month, day)
                except ValueError:
                    return None
            return candidate.isoformat(), match.group(0)

    cue = _DATE_CUE.search(text)
    if cue:
        for day, start, end in day_matches:
            if start < cue.end():
                continue
            gap = text[cue.end():start]
            if not _DATE_GAP.fullmatch(gap):
                continue
            year, month = today.year, today.month
            try:
                candidate = date(year, month, day)
            except ValueError:
                return None
            if candidate <= today:
                month += 1
                if month > 12:
                    year, month = year + 1, 1
                try:
                    candidate = date(year, month, day)
                except ValueError:
                    return None
            return candidate.isoformat(), text[cue.start():end].strip(" ,।")
    return None


def extract_fields(transcript: str, today: date | str | None = None) -> dict[str, Any]:
    """Extract only values supported by transcript evidence; retain each source span."""
    base = date.fromisoformat(today) if isinstance(today, str) else (today or date.today())
    record = empty_record()
    text = transcript.strip()
    if not text:
        return record
    visit = _parse_visit_date(text, base)
    month_mentioned = any(
        re.search(rf"(?<![A-Za-z]){re.escape(month)}(?![A-Za-z])", text, re.I)
        for month in MONTHS
    )

    # Name follows a name marker or precedes the first age phrase.
    name_match = re.search(r"(?:\b(?:naam|name)\b|नाम)\s*[:,-]?\s*([^,।;]+)", text, re.IGNORECASE)
    if not name_match:
        name_match = re.search(
            r"\bvisit\s+mein\s+([^\W\d_]+(?:[-'][^\W\d_]+)?(?:\s+[^\W\d_]+(?:[-'][^\W\d_]+)?){0,2})",
            text,
            re.I,
        )
    if name_match:
        candidate = name_match.group(1)
        candidate = re.split(r"\b(?:umar|age)\b|उम्र", candidate, flags=re.I)[0]
        candidate = _trim_name(candidate)
        if _plausible_name(candidate):
            _set(record, "name", candidate, name_match.group(0))
    else:
        age_marker = re.search(r"\b(?:age|umar)\b|उम्र", text, re.I)
        age_start = age_marker.start() if age_marker else None
        age_end = age_marker.end() if age_marker else None
        if age_marker:
            prefix = text[:age_start]
            candidate = _trim_name(re.sub(r"[,।.:-]+$", "", prefix))
            if _plausible_name(candidate):
                _set(record, "name", candidate, prefix.strip(" ,।."))
        else:
            for _, _, start, end in find_numbers(text):
                tail = text[end:min(len(text), end + 12)]
                if re.match(r"\s*(?:saal\b|साल|years?\b)", tail, re.I):
                    age_start, age_end = start, end
                    break
        if age_start is not None and not name_match and not age_marker:
            prefix = text[:age_start]
            # Do not treat a leading label or greeting as a person's name.
            candidate = _trim_name(prefix)
            if _plausible_name(candidate):
                _set(record, "name", candidate, prefix.strip(" ,।."))

    # Age is explicitly paired with age/umar or a year marker.
    age_match = re.search(r"(?:age|umar|उम्र)\s*[:,-]?\s*([^,;।]+)", text, re.I)
    age_num = None
    if age_match:
        nums = find_numbers(age_match.group(1))
        if nums:
            age_num = nums[0][0]
            _set(record, "age_years", int(age_num), age_match.group(0))
    if age_num is None:
        for value, source, start, end in find_numbers(text):
            tail = text[end:min(len(text), end + 14)]
            if re.match(r"\s*(?:saal\b|साल|years?\b)", tail, re.I):
                age_num = value
                _set(record, "age_years", int(value), text[start:min(len(text), end + len(tail[:8]))])
                break

    # A short name-only utterance is valid partial input; do not leave it blank.
    if record["name"]["value"] is None:
        field_cue = visit or month_mentioned or _DATE_CUE.search(text) or re.search(
            r"\b(?:bp|blood pressure|weight|wazan|hb|age|umar|iron|ifa|visit|checkup|appointment|meeting|date)\b|"
            r"बीपी|वजन|वज़न|हीमोग्लोबिन|आयरन|उम्र|महीना|साल|तारीख",
            text,
            re.I,
        )
        danger_mentioned = any(re.search(pattern, text, re.I) for patterns in DANGER_KEYWORDS.values() for pattern in patterns)
        command_only = re.fullmatch(r"\s*(?:save|undo|haan|han|yes|no|nahi|nahin|repeat|dobara|ho gaya|हो गया|सेव)\s*", text, re.I)
        if not field_cue and not danger_mentioned and not command_only:
            candidate = _trim_name(text)
            if _plausible_name(candidate):
                _set(record, "name", candidate, text)

    month = _month_number(text)
    if month:
        value, source = month
        m = re.search(re.escape(source), text, re.I)
        if m:
            _set(record, "months_pregnant", value, m.group(0))

    bp = re.search(
        r"(?:(?<!\w)b\.?\s*p\.?(?!\w)|blood\s+press?ure|blood\s+pressure|"
        r"बी\s*पी|बीपी|ब्लड\s+प्रेशर|रक्त\s*(?:चाप|दाब))",
        text,
        re.I,
    )
    if bp:
        after = text[bp.end():]
        nums = _bp_pair_numbers(after[:80])
        if len(nums) >= 2:
            first, second = nums[0], nums[1]
            separator = after[first[3]:second[2]]
            paired = re.fullmatch(
                r"[\s,;:/\\-]*(?:(?:over|by|bai|baye|baaye|slash|upon|and|बाय|और|से|पर|बटा|स्लैश))?[\s,;:/\\-]*",
                separator,
                re.I,
            )
            if paired:
                s1 = bp.end() + first[2]
                e1 = bp.end() + first[3]
                s2 = bp.end() + second[2]
                e2 = bp.end() + second[3]
                full_source = text[bp.start():e2]
                _set(record, "bp_systolic", first[0], text[s1:e1])
                _set(record, "bp_diastolic", second[0], text[s2:e2])
                record["bp_systolic"]["source_span"] = full_source
                record["bp_diastolic"]["source_span"] = full_source

    for field, pattern in (
        ("bp_systolic", _BP_SYSTOLIC_LABEL),
        ("bp_diastolic", _BP_DIASTOLIC_LABEL),
    ):
        label = pattern.search(text)
        if label:
            labeled_value = _bp_value_for_label(text, label, prefer_after=field == "bp_diastolic")
            if labeled_value:
                value, start, end = labeled_value
                source_span = text[start:end]
                _set(record, field, value, source_span)
                record[field]["source_span"] = source_span

    weight_match = re.search(r"(?:weight|wazan|wajan|वज़न|वजन)", text, re.I)
    if weight_match:
        nums = find_numbers(text[weight_match.end():weight_match.end()+50])
        if nums:
            value, source, start, end = nums[0]
            absolute_end = weight_match.end() + end
            _set(record, "weight_kg", float(value), text[weight_match.start():absolute_end])

    hb_match = re.search(r"(?:\bhb\b|haemoglobin|hemoglobin|हीमोग्लोबिन|एचबी|खून|khoon)", text, re.I)
    if hb_match:
        nums = find_numbers(text[hb_match.end():hb_match.end()+50])
        if nums:
            value, source, start, end = nums[0]
            absolute_end = hb_match.end() + end
            _set(record, "haemoglobin_g_dl", float(value), text[hb_match.start():absolute_end])

    iron_match = re.search(r"\b(?:iron|ifa)\b|आयरन", text, re.I)
    if not iron_match:
        pill_match = re.search(r"\b(?:goli(?:yan|yaan|ya)?)\b|गोल(?:ी|ियां|ियां)", text, re.I)
        if pill_match:
            preceding = text[max(0, pill_match.start() - 32):pill_match.start()]
            if not re.search(r"\bcalcium\b|कैल्शियम", preceding, re.I):
                iron_match = pill_match
    if iron_match:
        end = min(len(text), iron_match.end() + 56)
        context = text[max(0, iron_match.start()-10):end]
        negated = bool(re.search(r"(?:nahi|nahin|नहीं)\s*(?:di|dii|diya|diye|दी|दीं|दिए|दिया)?", context, re.I))
        affirmative = bool(re.search(r"(?:di|dii|diya|diye|given|दी|दीं|दिए|दिया)", context, re.I))
        if negated or affirmative:
            _set(record, "iron_tablets_given", not negated, context.strip())
            count_match = re.search(r"(\d+|[\w़]+)\s*(?:goli|goliyan|गोली|गोलियां)", context, re.I)
            if count_match:
                record["iron_tablets_given"]["count"] = count_match.group(1)

    if visit:
        _set(record, "next_visit_date", visit[0], visit[1])

    found: list[str] = []
    found_sources: list[str] = []
    for label, patterns in DANGER_KEYWORDS.items():
        match: re.Match[str] | None = None
        for pattern in patterns:
            candidate = re.search(pattern, text, re.I)
            if candidate is not None and not _is_negated_symptom(text, candidate):
                match = candidate
                break
        if match:
            found.append(label)
            found_sources.append(match.group(0))
    if found:
        _set(record, "danger_signs", found, found_sources[0])
        record["danger_signs"]["source_spans"] = found_sources
    return record


# Compatibility-friendly descriptive alias for tests and API code.
extract = extract_fields
