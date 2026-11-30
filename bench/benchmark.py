"""Run the reproducible local extraction benchmark; metrics are measured, never hard-coded."""
from __future__ import annotations
import json
import statistics
import time
from datetime import date
from pathlib import Path
import sys
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from backend.extractor import extract_fields
from backend.dialogue import dialogue_turn
from backend.schemas import empty_record

TODAY=date(2026,11,29)
FIELDS=["name","age_years","months_pregnant","bp_systolic","bp_diastolic","weight_kg","haemoglobin_g_dl","iron_tablets_given","next_visit_date","danger_signs"]

def main():
    notes=json.loads((ROOT/"data"/"sample_notes.json").read_text(encoding="utf-8"))
    matches={field:0 for field in FIELDS}; fully=0; times=[]; corrections=0
    for note in notes:
        start=time.perf_counter()
        actual=extract_fields(note["transcript"],TODAY)
        elapsed=(time.perf_counter()-start)*1000
        times.append(elapsed)
        expected=note["ground_truth"]
        good=True
        for field in FIELDS:
            equal=actual[field]["value"]==expected.get(field)
            matches[field]+=int(equal); good=good and equal
        fully+=int(good)
        state,record,_,issues=dialogue_turn("LISTENING",empty_record(),note["transcript"],TODAY)
        if state["phase"]=="CORRECTING":
            corrections+=1
            if note["id"]=="demo-4":
                state,record,_,issues=dialogue_turn(state,record,"nahi 700 nahi 70",TODAY)
    total=len(notes)
    lines=["# AshaBol extraction benchmark", "", "Measured on 20 bundled synthetic notes using the rule-based extractor; results describe agreement with these notes only.",
           "Benchmark date: 2026-11-29 (fixed so relative date phrases are reproducible).", "",
           f"Synthetic notes: {total}", "", "## Exact-match agreement with bundled synthetic labels", "", "| Field | Exact matches |", "|---|---:|"]
    for field in FIELDS:
        lines.append(f"| `{field}` | {matches[field]}/{total} |")
    lines += ["", "## Overall", "", f"Records matching all bundled synthetic labels: {fully}/{total}.",
              f"Notes requiring a read-back correction in the scripted dialogue: {corrections}/{total}.",
              f"Average parse time: {statistics.mean(times):.3f} ms per note (single measured run per note).", "",
              "This is a small synthetic demonstration benchmark, not an estimate of real-world extraction performance, clinical accuracy, or time saved.", ""]
    (ROOT/"bench"/"results.md").write_text("\n".join(lines),encoding="utf-8")
    print("\n".join(lines))
if __name__=="__main__": main()
