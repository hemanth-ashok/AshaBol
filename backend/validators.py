"""ANC field validation. Validation reports; it never changes spoken values."""
from __future__ import annotations

import math
from datetime import date, timedelta
from typing import Any
from backend.schemas import FIELD_ORDER, REQUIRED_FIELDS

RANGES: dict[str, tuple[float, float]] = {
    "age_years": (12, 50), "months_pregnant": (1, 9),
    "bp_systolic": (70, 250), "bp_diastolic": (40, 150),
    "weight_kg": (30, 150), "haemoglobin_g_dl": (3.0, 18.0),
}


def _entry(record: dict[str, Any], key: str) -> dict[str, Any]:
    value = record.get(key)
    if isinstance(value, dict) and "value" in value:
        return value
    return {"value": value, "status": "missing", "source": "", "reason": ""}


def _parse_today(today: date | str | None) -> date:
    if isinstance(today, date):
        return today
    if isinstance(today, str):
        try:
            return date.fromisoformat(today)
        except ValueError:
            pass
    return date.today()


def validate_record(record: dict[str, Any], today: date | str | None = None) -> list[dict[str, str]]:
    """Return field-specific issues and mark invalid entries check without coercion."""
    issues: list[dict[str, str]] = []
    for key, (low, high) in RANGES.items():
        item = _entry(record, key)
        value = item.get("value")
        if value is None or value == "":
            continue
        try:
            numeric = float(value)
        except (TypeError, ValueError):
            item["status"] = "check"
            item["reason"] = f"{key} is not a number; please repeat"
            issues.append({"field": key, "reason": item["reason"]})
            continue
        if not math.isfinite(numeric) or numeric < low or numeric > high:
            item["status"] = "check"
            item["reason"] = f"{key.replace('_', ' ')} {value} is outside {low:g}–{high:g}; please repeat"
            issues.append({"field": key, "reason": item["reason"]})
        elif item.get("status") == "check":
            # A replacement may now satisfy the range; do not keep a stale red status.
            item["status"] = "heard"
            item["reason"] = ""
    systolic = _entry(record, "bp_systolic").get("value")
    diastolic = _entry(record, "bp_diastolic").get("value")
    if systolic is not None and diastolic is not None:
        try:
            if float(systolic) <= float(diastolic):
                for key in ("bp_systolic", "bp_diastolic"):
                    item = _entry(record, key)
                    item["status"] = "check"
                    item["reason"] = "BP systolic must be greater than diastolic; please repeat"
                issues.append({"field": "bp_systolic", "reason": "BP systolic must be greater than diastolic; please repeat"})
            else:
                for key in ("bp_systolic", "bp_diastolic"):
                    item = _entry(record, key)
                    if item.get("status") == "check" and item.get("reason") == "BP systolic must be greater than diastolic; please repeat":
                        item["status"] = "heard"
                        item["reason"] = ""
        except (TypeError, ValueError):
            pass
    date_item = _entry(record, "next_visit_date")
    date_value = date_item.get("value")
    if date_value:
        try:
            parsed = date.fromisoformat(str(date_value))
            base = _parse_today(today)
            if parsed < base or parsed > base + timedelta(days=90):
                date_item["status"] = "check"
                date_item["reason"] = "next visit date must be today or within the next 90 days"
                issues.append({"field": "next_visit_date", "reason": date_item["reason"]})
        except ValueError:
            date_item["status"] = "check"
            date_item["reason"] = "next visit date must use YYYY-MM-DD"
            issues.append({"field": "next_visit_date", "reason": date_item["reason"]})
    name = _entry(record, "name")
    if name.get("value") is not None and not str(name["value"]).strip():
        name["status"] = "check"
        name["reason"] = "name cannot be empty"
        issues.append({"field": "name", "reason": name["reason"]})
    return issues


def missing_fields(record: dict[str, Any], include_check: bool = False) -> list[str]:
    missing: list[str] = []
    for key in REQUIRED_FIELDS:
        item = _entry(record, key)
        value = item.get("value")
        if value is None or value == "" or item.get("status") == "missing":
            missing.append(key)
        elif include_check and item.get("status") == "check":
            missing.append(key)
    return missing


def statuses(record: dict[str, Any]) -> dict[str, str]:
    return {key: str(_entry(record, key).get("status", "missing")) for key in FIELD_ORDER}


def mark_confirmed(record: dict[str, Any]) -> None:
    for key in FIELD_ORDER:
        item = _entry(record, key)
        if item.get("value") is not None and item.get("status") not in ("missing", "check"):
            item["status"] = "confirmed"
