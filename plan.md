# AshaBol — Implementation and Design Plan

## Product and implementation approach

Build the brief as a working, single-flow ANC visit recorder for synthetic demo data. Voice is the primary input through the browser Web Speech API (`hi-IN` by default, with `en-IN` as a selectable alternative); typing and four built-in sample notes remain usable fallbacks. The browser sends each utterance and the client-held session to a stateless FastAPI API. Original Python modules normalize Hindi/Hinglish numerals, extract only said fields with spans, validate ranges/plausibility, manage the dialogue state, construct Hindi number-word read-backs, and export row/CSV/JSON. Pydantic v2 schemas define the request and response. No database, server-side session, medical advice, government-system integration, or required key. Browser `localStorage` stores only the user's local list for the day.

The frontend is plain HTML, CSS, and vanilla JavaScript, optimized for 360px screens, accessible status text/icons, large touch targets, visible synthetic-data and no-advice disclosures, speech read-back, audio controls, and complete typing/sample fallbacks. Speech recognition is explicitly disclosed as Chrome's network-backed Web Speech API; UI messages explain permission, internet, and unsupported-browser failure modes. Any configured optional LLM key is reported as enabled/key-not-set, but rule-based extraction remains functional and authoritative.

The app runs locally with Python 3.11, FastAPI, Pydantic v2 and uvicorn; Docker Compose publishes it at `http://localhost:8000` without an environment file. The managed Preview command will run the same FastAPI app on the project's configured runtime port, expected to be 3000. No external integration or credential is required.

## Project structure

- `backend/main.py`: FastAPI routes, static frontend mounting, health and sample endpoints.
- `backend/numbers_hi.py`: Hindi/Roman/Devanagari integer and decimal parsing and Hindi number words.
- `backend/extractor.py`: rule-based transcript-to-field extraction and source spans.
- `backend/validators.py`: domain ranges, plausibility checks, missing statuses and status mapping.
- `backend/dialogue.py`: pure session transition function, correction/confirmation/missing/save/undo flow.
- `backend/readback.py`: Devanagari and Roman display prompts with Hindi spoken number words.
- `backend/exporter.py`: register row, CSV and JSON serializers.
- `backend/schemas.py`: Pydantic v2 API/session/record/field models.
- `frontend/index.html`, `style.css`, `app.js`: one-page mobile-first voice UI.
- `data/sample_notes.json`: 20 fictional transcripts and ground-truth fields, including the four specified demo cases.
- `tests/`: pytest coverage for numerals, extraction, validators and dialogue.
- `bench/benchmark.py`, `bench/results.md`: reproducible real extraction metrics; never claim time savings.
- Root `Dockerfile`, `docker-compose.yml`, `requirements.txt`, `README.md`: reproducible launch and honest usage/dependency/safety documentation.

## Design

Three distinct visual directions considered: (1) **Field notebook / ASHA field-kit** (0.06), (2) clinical hospital dashboard (0.04), and (3) playful consumer chat assistant (0.03). Chosen: **Field notebook / ASHA field-kit**.

- **Design movement:** contemporary field-tool editorial design: practical printed forms, labeled tabs, and ink-like type, without hospital-dashboard coldness.
- **Core principles:** voice-first and immediate; calm and legible outdoors/on small screens; every extracted value is auditable to heard words; error states are explicit and nonjudgmental.
- **Color philosophy:** warm paper background and deep ink text suggest a familiar register; teal is the ownable action color; amber and red are reserved for missing and check statuses, paired with symbols and labels. Green and blue identify confirmed and heard, never color alone.
- **Layout paradigm:** a vertically paced field notebook with a top honesty strip, oversized centered record button, transcript as an annotated note, and a single-column record card; controls stay in thumb reach with no horizontal scroll.
- **Signature elements:** a teal circular mic button with a soft listening pulse; ruled-paper transcript surface with highlighted source spans; compact field labels paired with tactile status chips and icons.
- **Interaction philosophy:** tap once to listen, tap again to stop; app reads a short next step and every extracted number back; confirmation, correction and save remain voice-led, with quiet visible fallback buttons.
- **Animation:** restrained 1.4-second expanding mic pulse only while listening; brief status-chip transitions; no decorative motion during read-back; respect reduced-motion preferences.
- **Typography system:** system sans for controls and Latin text; Noto Sans Devanagari fallback stack for Hindi; 18px minimum body copy, stronger 24px labels and large 32px mic prompt.
- **Brand essence:** “A spoken visit note that becomes a checkable register entry for ASHA workers.” Personality: grounded, clear, respectful.
- **Brand voice:** short, neutral, encouraging; example: “बोलकर रिकॉर्ड करें” and “कृपया यह संख्या दोबारा बताएं।”
- **Wordmark & logo:** AshaBol wordmark with a custom speech-tail underline and a small register-check glyph, rendered in inline CSS/SVG-free text/CSS motif so it needs no external assets.
- **Signature brand color:** field teal `#0E756D`.
