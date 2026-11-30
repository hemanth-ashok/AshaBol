"""Hindi/Hinglish numeral parsing and spoken number formatting."""
from __future__ import annotations

import re
from typing import Any

_DIGIT_MAP = str.maketrans("०१२३४५६७८९", "0123456789")

# Hindi cardinal numbers are irregular; keep an explicit, auditable lexicon.
_HINDI_0_99 = [
    "शून्य", "एक", "दो", "तीन", "चार", "पाँच", "छह", "सात", "आठ", "नौ",
    "दस", "ग्यारह", "बारह", "तेरह", "चौदह", "पंद्रह", "सोलह", "सत्रह", "अठारह", "उन्नीस",
    "बीस", "इक्कीस", "बाईस", "तेईस", "चौबीस", "पच्चीस", "छब्बीस", "सत्ताईस", "अट्ठाईस", "उनतीस",
    "तीस", "इकतीस", "बत्तीस", "तैंतीस", "चौंतीस", "पैंतीस", "छत्तीस", "सैंतीस", "अड़तीस", "उनतालीस",
    "चालीस", "इकतालीस", "बयालीस", "तैंतालीस", "चवालीस", "पैंतालीस", "छियालीस", "सैंतालीस", "अड़तालीस", "उनचास",
    "पचास", "इक्यावन", "बावन", "तिरपन", "चौवन", "पचपन", "छप्पन", "सत्तावन", "अट्ठावन", "उनसठ",
    "साठ", "इकसठ", "बासठ", "तिरसठ", "चौंसठ", "पैंसठ", "छियासठ", "सड़सठ", "अड़सठ", "उनहत्तर",
    "सत्तर", "इकहत्तर", "बहत्तर", "तिहत्तर", "चौहत्तर", "पचहत्तर", "छिहत्तर", "सतहत्तर", "अठहत्तर", "उन्नासी",
    "अस्सी", "इक्यासी", "बयासी", "तिरासी", "चौरासी", "पचासी", "छियासी", "सत्तासी", "अट्ठासी", "नवासी",
    "नब्बे", "इक्यानवे", "बानवे", "तिरानवे", "चौरानवे", "पचानवे", "छियानवे", "सत्तानवे", "अट्ठानवे", "निन्यानवे",
]
_ROMAN_ALIASES: dict[int, tuple[str, ...]] = {
    0: ("shunya", "shoonya", "zero"), 1: ("ek", "ik", "aik"), 2: ("do", "doh"),
    3: ("teen", "tin"), 4: ("char", "chaar"), 5: ("paanch", "panch"),
    6: ("chhe", "chhah", "cheh", "chah", "chhathe", "chhathey", "chhatthe"),
    7: ("saat", "sat"), 8: ("aath", "ath"),
    9: ("nau", "no"), 10: ("das", "dass"), 11: ("gyarah", "gyaarah"),
    12: ("barah", "baarah"), 13: ("terah", "terah"), 14: ("chaudah",),
    15: ("pandrah", "pandra"), 16: ("solah",), 17: ("satrah",), 18: ("atharah", "attharah"),
    19: ("unnis", "unees"), 20: ("bees", "bis"), 21: ("ikkis", "ikkees"),
    22: ("baais", "bais"), 23: ("teis",), 24: ("chaubis", "chaubees"),
    25: ("pachis", "pachees", "paccheis"), 26: ("chhabbis", "chabbis"), 27: ("sattais", "sattaees"),
    28: ("atthais", "athais"), 29: ("untis", "untees"), 30: ("tees",),
    31: ("ikattis", "ikattees"), 32: ("battis",), 33: ("taintees", "taintees"),
    34: ("chauntis", "chauntees"), 35: ("paintis", "paintees"), 36: ("chhattis", "chhattees"),
    37: ("saintis", "saintees"), 38: ("adhtis", "adhtrees"), 39: ("untalis", "untalees"),
    40: ("chalis", "chalees", "chaalis"), 41: ("iktalis", "iktalees"), 42: ("bayalis", "bayalees"),
    43: ("tetalis", "tetalees"), 44: ("chavalis", "chawalis"), 45: ("paintalis", "paintalees"),
    46: ("chhiyalis", "chiyalis"), 47: ("saintalis", "saintalees"), 48: ("adtalis", "adtalees"),
    49: ("unchas", "unchaas"), 50: ("pachas", "pachaas"), 51: ("ikyavan", "ikavan"),
    52: ("bavan", "baavan"), 53: ("tirpan", "teepan"), 54: ("chauvan", "chouvan"),
    55: ("pachpan", "pachpan"), 56: ("chhappan",), 57: ("sattavan",), 58: ("atthavan", "athavan"),
    59: ("unsath",), 60: ("saath", "sath"), 61: ("iksath",), 62: ("basath",),
    63: ("tirsath",), 64: ("chausath",), 65: ("painsath",), 66: ("chhiyasath",),
    67: ("sadsath",), 68: ("adsath",), 69: ("unhattar",), 70: ("sattar", "sathhar"),
    71: ("ikhattar",), 72: ("bahattar",), 73: ("tihattar",), 74: ("chauhattar",),
    75: ("pachhattar",), 76: ("chhihattar",), 77: ("satahattar",), 78: ("athhattar",),
    79: ("unasi", "unnasi"), 80: ("assi", "asii"), 81: ("ikyasi",), 82: ("bayasi",),
    83: ("tirasi",), 84: ("chaurasi",), 85: ("pachasi",), 86: ("chhiyasi",),
    87: ("sattasi",), 88: ("atthasi",), 89: ("navasi",),
    90: ("nabbe", "navve", "nabbey", "nabey", "nabbay"),
    91: ("ikyanve",), 92: ("banve",), 93: ("tiranve",), 94: ("chauranve",),
    95: ("pachanve",), 96: ("chhiyanve",), 97: ("sattanve",), 98: ("atthanve",),
    99: ("ninyanve", "ninyanve"),
}
_WORD_VALUES: dict[str, int] = {}
for _i, _word in enumerate(_HINDI_0_99):
    _WORD_VALUES[_word] = _i
    _WORD_VALUES[_word.replace("़", "")] = _i
for _i, _aliases in _ROMAN_ALIASES.items():
    for _alias in _aliases:
        _WORD_VALUES[_alias] = _i
_WORD_VALUES.update({"sau": 100, "so": 100, "सौ": 100, "hundred": 100})
_ENGLISH_ONES = (
    "zero", "one", "two", "three", "four", "five", "six", "seven", "eight", "nine",
    "ten", "eleven", "twelve", "thirteen", "fourteen", "fifteen", "sixteen",
    "seventeen", "eighteen", "nineteen",
)
_ENGLISH_TENS = {
    "twenty": 20, "thirty": 30, "forty": 40, "fifty": 50, "sixty": 60,
    "seventy": 70, "eighty": 80, "ninety": 90,
}
_WORD_VALUES.update({word: value for value, word in enumerate(_ENGLISH_ONES)})
_WORD_VALUES.update(_ENGLISH_TENS)
_HALF_PREFIXES = {"saade", "saadhe", "sade", "साढ़े", "साढे"}
_DECIMAL_MARKERS = {"point", "दशमलव", "पॉइंट", "bindu"}
_TOKEN_RE = re.compile(r"\d+(?:[.,]\d+)?|[\w़\u0900-\u097f]+", re.UNICODE)


def normalize_digits(text: str) -> str:
    """Translate Devanagari digits to ASCII without changing other text."""
    return text.translate(_DIGIT_MAP)


def _word_number(tokens: list[str]) -> int | float | None:
    if not tokens:
        return None
    tokens = [token.lower().strip(".,!?;:") for token in tokens]
    if len(tokens) == 2 and tokens[0] in _HALF_PREFIXES:
        base = _WORD_VALUES.get(tokens[1])
        if base is not None:
            return base + 0.5
    # Speech recognizers sometimes render 110 as the spoken digits “one ten”.
    if tokens == ["one", "ten"]:
        return 110
    # In BP dictation, English “one twenty” conventionally means 120.
    if len(tokens) in (2, 3) and tokens[0] == "one" and tokens[1] in _ENGLISH_TENS:
        remainder = 0
        if len(tokens) == 3:
            remainder = _WORD_VALUES.get(tokens[2], -1)
            if not 1 <= remainder <= 9:
                return None
        return 100 + _ENGLISH_TENS[tokens[1]] + remainder
    total = 0
    current = 0
    decimal_at: int | None = None
    decimal_digits = ""
    saw = False
    for token in tokens:
        token = token.lower().strip(".,!?;:")
        if token in _DECIMAL_MARKERS:
            if decimal_at is not None:
                break
            decimal_at = 0
            continue
        if decimal_at is not None:
            if token.isdigit():
                decimal_digits += token
                saw = True
                continue
            value = _WORD_VALUES.get(token)
            if value is None or value >= 10:
                break
            decimal_digits += str(value)
            saw = True
            continue
        if token.isdigit():
            value = int(token)
        elif re.fullmatch(r"\d+[.,]\d+", token):
            return float(token.replace(",", "."))
        else:
            value = _WORD_VALUES.get(token)
            if value is None:
                break
        saw = True
        if value == 100:
            current = (current or 1) * 100
            total += current
            current = 0
        else:
            current += value
    if not saw:
        return None
    number = total + current
    if decimal_at is not None:
        if not decimal_digits:
            return None
        return float(f"{number}.{decimal_digits}")
    return number


def parse_number(text: str) -> int | float | None:
    """Parse a standalone Hindi/Roman/Devanagari number phrase."""
    normalized = normalize_digits(text).strip()
    direct = re.fullmatch(r"\s*(\d+(?:[.,]\d+)?)\s*", normalized)
    if direct:
        raw = direct.group(1).replace(",", ".")
        return float(raw) if "." in raw else int(raw)
    tokens = [m.group(0) for m in _TOKEN_RE.finditer(normalized)]
    if not tokens:
        return None
    return _word_number(tokens)


def find_numbers(text: str) -> list[tuple[int | float, str, int, int]]:
    """Find number phrases inside a transcript, returning value, source and offsets."""
    normalized = normalize_digits(text)
    matches = list(_TOKEN_RE.finditer(normalized))
    results: list[tuple[int | float, str, int, int]] = []
    i = 0
    while i < len(matches):
        token = matches[i].group(0).lower()
        if token in _HALF_PREFIXES and i + 1 < len(matches):
            next_token = matches[i + 1].group(0).lower()
            value = _word_number([token, next_token])
            if value is not None:
                start, end = matches[i].start(), matches[i + 1].end()
                source = text[start:end] if len(text) == len(normalized) else normalized[start:end]
                results.append((value, source, start, end))
                i += 2
                continue
        if token not in _WORD_VALUES and not re.fullmatch(r"\d+(?:[.,]\d+)?", token):
            i += 1
            continue
        start_i = i
        tokens: list[str] = []
        end_i = i
        while end_i < len(matches):
            if end_i > start_i:
                gap = normalized[matches[end_i - 1].end():matches[end_i].start()]
                if gap and not gap.isspace():
                    break
            candidate = matches[end_i].group(0).lower()
            if candidate in _WORD_VALUES or re.fullmatch(r"\d+(?:[.,]\d+)?", candidate):
                tokens.append(candidate)
                end_i += 1
            elif candidate in _DECIMAL_MARKERS and tokens:
                tokens.append(candidate)
                end_i += 1
            else:
                break
        value = _word_number(tokens)
        if value is not None:
            start = matches[start_i].start()
            end = matches[end_i - 1].end()
            source = text[start:end] if len(text) == len(normalized) else normalized[start:end]
            results.append((value, source, start, end))
            i = end_i
        else:
            i += 1
    return results


def number_to_hindi(value: Any) -> str:
    """Return a spoken Hindi number phrase for a finite number up to 999."""
    if isinstance(value, bool) or value is None:
        return str(value)
    number = float(value)
    integer = int(number)
    if integer < 0 or integer > 999:
        return normalize_digits(str(value))
    words: list[str] = []
    if integer >= 100:
        hundreds, remainder = divmod(integer, 100)
        words.extend([_HINDI_0_99[hundreds], "सौ"])
        integer = remainder
    if integer or not words:
        words.append(_HINDI_0_99[integer])
    phrase = " ".join(words)
    fraction = str(value).split(".", 1)[1] if "." in str(value) and not number.is_integer() else ""
    if fraction:
        digit_words = " ".join(_HINDI_0_99[int(d)] for d in fraction if d.isdigit())
        phrase += f" पॉइंट {digit_words}" if digit_words else ""
    return phrase


def number_phrase(value: Any) -> str:
    """Alias used by read-back code."""
    return number_to_hindi(value)
