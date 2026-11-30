"""Plain row, CSV and JSON export helpers."""
from __future__ import annotations
import csv
import io
import json
from typing import Any
from backend.schemas import FIELD_ORDER

EXPORT_LABELS = ["Name", "Age (years)", "Months pregnant", "BP systolic", "BP diastolic", "Weight (kg)", "Haemoglobin (g/dL)", "Iron tablets given", "Next visit date", "Danger signs"]


def values(record: dict[str, Any]) -> list[Any]:
    result = []
    for key in FIELD_ORDER:
        item = record.get(key)
        value = item.get("value") if isinstance(item, dict) else item
        if key == "danger_signs" and isinstance(value, list):
            value = "; ".join(value)
        if key == "iron_tablets_given" and value is not None:
            value = "Yes" if value else "No"
        result.append(value if value is not None else "")
    return result


def export_record(record: dict[str, Any], format: str) -> str:
    if format == "json":
        clean = {key: (item.get("value") if isinstance(item, dict) else item) for key, item in record.items()}
        return json.dumps(clean, ensure_ascii=False, indent=2)
    if format == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(EXPORT_LABELS)
        writer.writerow(values(record))
        return buffer.getvalue()
    if format == "row":
        return "\t".join(str(value) for value in values(record))
    raise ValueError("format must be row, csv, or json")
