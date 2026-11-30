# AshaBol

Built for India Runs on Voice (Scaler x Wispr Flow), theme Healthcare access.

AshaBol is a hackathon prototype for recording one ANC home-visit note by speaking Hindi or Hinglish. It extracts only information present in the note, checks required fields and ranges, reads the values back in Hindi words for confirmation, and exports a draft register row, CSV, or JSON.

> **Demo uses synthetic data only. AshaBol records data; it gives no medical advice.**

## The problem

ASHA workers may have to re-enter visit information across multiple forms and paper registers. AshaBol demonstrates one voice-first flow for structuring a synthetic antenatal-care visit note. It does not diagnose, recommend treatment, connect to government apps, or send records to an ANM or any other person.

## Run with Docker

Requires Docker Engine and the Docker Compose plugin. From the project root:

```sh
docker compose up --build
```

Open <http://localhost:8000>. The app starts without an `.env` file, account, or API key. To stop it, press Ctrl+C; use `docker compose down` in another terminal if needed.

## Run locally

Requires Python 3.11 and pip:

```sh
python3.11 -m venv .venv
. .venv/bin/activate
pip install -r requirements.txt
uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

Open <http://localhost:8000>. Tests use pytest (`pytest -q`). The benchmark is reproducible with `python bench/benchmark.py`; it rewrites `bench/results.md` with measured values using a fixed date for deterministic relative-date samples.

## How the voice flow works

1. Tap the large microphone and describe a visit, or play one of the four demo notes. The default recognition language is `hi-IN`; toggle to `en-IN` for English/romanized speech.
2. The browser posts the transcript and the client-held record/session to FastAPI. The Python parser extracts name, age, pregnancy month, blood pressure, weight, haemoglobin, iron tablets, next visit/meeting date, and any supported danger-sign keywords. It includes common speech spellings such as “chhathe”, “chaalis”, “nabbe”, and “wajan”. Meeting dates accept relative phrases (such as “tomorrow” or “next week”), day/month names in Hindi or English (“पाँच दिसंबर”, “5 December”), ordinal dates, and Indian day/month numeric dates. Each extracted field keeps its source phrase.
3. The app shows missing or implausible data and reads extracted values back using Hindi number words. Say “हाँ / सही है” to confirm, “नहीं” to identify a correction, or give a direct correction. The sample-four correction is “nahi 700 nahi 70”. The app does not silently repair values.
4. Fill required fields, confirm and say “save” to put the visit in the browser’s localStorage list for today. Export becomes available when required fields are complete.

### 3-minute demo script

- **0:00–0:30:** Show the synthetic-data and no-medical-advice banner; point out the speech-language toggle and “LLM assist: key not set”.
- **0:30–1:05:** Play sample 1. Show the extracted fields and Hindi spoken-number read-back, then tap Confirm.
- **1:05–1:35:** Play sample 2. It intentionally omits haemoglobin; show the missing-field prompt and provide a typed or spoken answer.
- **1:35–2:05:** Play sample 3. Show only the neutral “Flagged for ANM follow-up” label for the synthetic danger-sign words.
- **2:05–2:35:** Play sample 4. Show the out-of-range BP check, then say/type “nahi 700 nahi 70”; the corrected systolic/diastolic pair is revalidated before confirmation and save.
- **2:35–3:00:** Save to today’s browser-only list and demonstrate copy-row/CSV/JSON exports. Do not imply clinical validation or government integration.

## Dependencies and failure modes

The browser Web Speech API is the only speech-to-text path in this prototype. In supported Chrome browsers it needs internet access and sends captured audio to Google’s speech service; behavior and availability are controlled by the browser/provider. Microphone permission can be denied, recognition can fail on network loss, and some browsers do not implement the API. In each case, use the sample-note button or the typing box; the rule-based extractor and API do not require a speech or model key. Browser speech synthesis reads prompts aloud when available. If browser speech recognition becomes costly or unavailable, replace only the frontend transcription adapter with a consent-based, self-hosted/offline speech engine or an explicitly configured speech service; retain the same transcript-to-API boundary and disclose its data handling and costs.

The optional `LLM_API_KEY` is not required and is not used by the default parser. Health reports `key not set` when absent; all extraction, validation, dialogue and export features continue to work. If optional assistance is added later, it must only suggest extracted fields; the existing validators remain authoritative and must check every value.

## Safeguards and honest limitations

- All bundled examples and ground truth are fictional synthetic data. The visible banner says so.
- AshaBol records and structures data; it gives **no medical advice or diagnosis**. Danger-sign words create only a neutral “Flagged for ANM follow-up” marker.
- No government-system integration is implemented or claimed. Exports are text/files for manual handling.
- The API is stateless. No note/session is written to a server or database. The daily list is stored only in this browser’s localStorage and can be cleared from the page; this is not encrypted storage.
- Extraction is a transparent rule-based demo, not validated for clinical or production use. Hindi/Hinglish vocabulary, accents, ambiguous names, number variants, and dates may be missed. Review every value before copying.
- Values outside the configured ranges are flagged for repetition, not corrected automatically. Configured ranges are simple prototype rules, not clinical guidance.
- The benchmark was measured on 20 synthetic notes written for this prototype. It reports agreement with their bundled labels only; this is not a real-speech/general-accuracy estimate, clinical validation, or “time saved” measurement.

## Benchmark results

Measured with `python bench/benchmark.py` on 20 bundled synthetic notes using fixed date `2026-11-29`: the extractor matched the bundled labels for all 10 fields on these notes, and all 20 records matched their bundled labels. One note required a scripted read-back correction (1/20); average parse time was 2.706 ms per note in the latest single measured run. These are synthetic-corpus agreement counts, not a general accuracy estimate or clinical validation. Full results are in [`bench/results.md`](bench/results.md).

## Launch plan (draft)

- Pilot with a small group of ASHAs/ANMs via an NGO or district health partner.
- Add more visit types and languages.
- Explore an offline-first mode and a hosted speech option.
- Support export formats matching state health apps.

**AshaBol has not been tested with real ASHAs.** These are draft plans, not implemented capabilities or claims of readiness for real records.
