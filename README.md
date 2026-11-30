# Astra Voice: KYC confirmation calls in the customer's own language

[![CI](https://github.com/prajwalskandas31-sudo/Astra-KYC-Lab/actions/workflows/ci.yml/badge.svg)](https://github.com/prajwalskandas31-sudo/Astra-KYC-Lab/actions/workflows/ci.yml)

**Team Astra · Scaler × Wispr Flow "India Runs on Voice" · Theme: Livelihoods and small business**

Small brokers, NBFCs and microfinance firms spend whole days phoning customers to confirm KYC details, take consent and chase corrections. Many of those customers have already submitted documents but can't finish app or video KYC: they use keypad phones, have no data, or aren't comfortable in English.

**Astra Voice "calls" the customer in Kannada, Hindi or English.** It takes recorded consent, checks identity, reads their KYC details back one at a time, and captures spoken corrections. The business gets an audit-ready call record. The customer only speaks, with no app, typing or English needed.

> Astra Voice is a recorded confirmation and follow-up layer. It **supports** verification and does **not** replace SEBI in-person verification (IPV) or official KYC.

---

## Run it

```bash
git clone https://github.com/prajwalskandas31-sudo/Astra-KYC-Lab.git
cd Astra-KYC-Lab
docker compose up --build
```

Open **http://localhost:3000** in **Chrome or Edge** and allow the microphone when asked.

- No `.env` file and no API keys needed. The default demo mode uses the browser's built-in speech recognition and voices.
- Use `localhost`, not an IP address: browsers only allow the microphone on localhost or HTTPS.
- Port 3000 busy? Run `PORT=3001 docker compose up` (PowerShell: `$env:PORT=3001; docker compose up`) and open that port.
- **Voices:** Microsoft Edge ships natural Kannada and Hindi voices. Chrome on Windows/macOS usually has Hindi but not Kannada; then Astra speaks romanised Kannada with an Indian-English voice and shows native-script captions.
- Browser speech recognition needs an internet connection; the app itself does not.
- No microphone, or using Firefox? The call screen has a typed fallback, so the full flow still works.

## Try the demo (2 minutes)

1. On the dashboard, click **Start call** for **Ramesh Kumar** (Kannada).
2. Astra greets him in Kannada and asks for recorded consent. Say **"ಹೌದು"** (houdu) or **"haan"**.
3. It asks for the date of birth. Say **"12 June 1978"**. Any order and any language works, e.g. "ಜೂನ್ 12 1978" or "twelve June nineteen seventy eight".
   - Say a wrong date to see the **PAN fallback**, then say **"4 8 2 1"**.
4. It reads back the name. Say **"ಹೌದು"**.
5. It reads back the address. Say **"ಇಲ್ಲ, 21 MG Road, Hubli"**. Astra repeats it back; say **"ಹೌದು"** to confirm.
6. The call closes with a summary. Open **View call record** to see the transcript (original + English), consent timestamp, verification result and the flagged correction, and download it as JSON or TXT.

The call screen has a cheat sheet with each customer's record and phrases to try.

## What the call handles

| Situation | What Astra does |
|---|---|
| Consent "no / ಬೇಡ / नहीं" | Polite close, status **Refused** |
| Date of birth mismatch | Repeats what it heard, asks last 4 PAN digits |
| PAN mismatch too | Ends politely, status **Needs human** |
| Unclear or irrelevant answer | 1st: rephrases more simply · 2nd: offers yes/no or an example · 3rd: hands off (**Needs human**) |
| ~6 s silence | "Sorry, I couldn't hear you…" · twice in a row: ends, status **No answer** (retry later) |
| "Talk to a person / ಮನುಷ್ಯರ ಜೊತೆ / किसी इंसान से" | Immediate handoff, **Needs human** |
| Reply in another language, or "speak in Hindi" | Switches language and continues |
| Low recognition confidence | Re-asks instead of guessing |
| "What? / Repeat that / ಏನಂದ್ರಿ / क्या?" | Repeats the question without counting it as a failure |
| Customer repeats the value on record instead of "yes" | Treated as confirmation |
| Many numbers in one answer (guessing) | Treated as unclear; only one unambiguous date / exactly 4 PAN digits can match |
| Pauses mid-answer ("12 June… 1978") | Keeps listening until ~1.4 s after the last word |
| Numbers, dates, digits, corrections | Always repeated back before saving |
| Code-mixed speech (Kanglish, Hinglish) | Native script, romanised and mixed words all understood |
| Customer hangs up, or the tab is closed mid-call | Call saved, status **No answer** |

Statuses on the dashboard: `Pending`, `Completed`, `Needs human`, `No answer`, `Refused`. Corrections are flagged for staff review and never auto-applied.

## Configuration

Everything is optional. See [`.env.example`](.env.example).

| Variable | Default | Purpose |
|---|---|---|
| `VOICE_PROVIDER` | `demo` | `demo` = browser speech (no key) · `sarvam` = Sarvam AI STT/TTS · `local` = reserved for self-hosted models |
| `SARVAM_API_KEY` | *(empty)* | Needed only for `sarvam`. If missing, the app shows a **"Key not set"** banner and falls back to demo mode; it never crashes. |
| `SARVAM_TTS_MODEL` / `SARVAM_TTS_SPEAKER` / `SARVAM_STT_MODEL` / `SARVAM_BASE_URL` | `bulbul:v2` / `anushka` / `saarika:v2.5` / `https://api.sarvam.ai` | Sarvam overrides |
| `BUSINESS_NAME` | `Astra Finance` | Name the agent introduces itself with |
| `PORT` | `3000` | Host port for the web app |
| `DATABASE_PATH` | `/data/astra.db` | SQLite file (on a named Docker volume) |

## Architecture

```
Browser (Chrome)                                Docker container :3000 (FastAPI)
┌──────────────────────────────┐   text    ┌────────────────────────────────────────────┐
│ Mic → SpeechRecognition       │ ───────▶ │ /api/calls/{id}/turn                         │
│   (kn-IN / hi-IN / en-IN)     │          │   nlu.py      yes/no, numbers, dates,        │
│ speechSynthesis ← reply       │ ◀─────── │                 language, handoff (kn/hi/en) │
│ (romanised fallback if no     │  reply   │   dialogue.py state machine + error handling │
│  Kannada/Hindi voice)         │          │   prompts.py  kn / hi / en lines             │
└──────────────────────────────┘           │   db.py       SQLite: customers, calls, turns│
   optional: /api/tts, /api/stt ─────────▶ │   providers.py Sarvam proxy (key-gated)      │
                                           │   web/        dashboard, call, record pages  │
                                           └────────────────────────────────────────────┘
```

- **Voice-first:** in demo mode speech recognition and synthesis run in the browser. The server receives only text, so the image is small (~240 MB) with no model downloads.
- **Swappable providers:** STT/TTS sit behind `VOICE_PROVIDER`. Sarvam AI (Indian, strong Indic languages) is the first real provider; AI4Bharat IndicConformer / Indic TTS (self-hostable) is the planned fallback.
- **Deterministic dialogue:** the rule-based engine needs no LLM and no key, and it is fully unit-tested. An LLM can later be added for free-form understanding behind the same interface.

```
astra-voice/
  server/   main.py (API + static UI) · dialogue.py · nlu.py · prompts.py · db.py · providers.py
  web/      index.html (dashboard) · call.html · record.html · js/ · css/
  tests/    test_engine.py (NLU + call flows) · test_api.py (API end to end)
```

### Run without Docker / run tests

```bash
cd astra-voice
python -m venv .venv && .venv/bin/pip install -r requirements-dev.txt   # Windows: .venv\Scripts\pip
.venv/bin/python -m pytest -q
.venv/bin/uvicorn server.main:app --port 3000
```

## Dependencies and what happens if they fail

| Dependency | Used for | If it gets costly or stops working |
|---|---|---|
| Browser Web Speech API (Chrome/Edge) | Demo STT + TTS | Typed fallback in the UI; switch to Sarvam or self-hosted models |
| Sarvam AI (optional) | Production Indic STT/TTS | Automatic fallback to browser voice; AI4Bharat open models (self-hosted) as the next provider |
| SQLite | Storage | Local file; no external service |

## Roadmap (after Round 2)

- Real phone calls via Exotel / Plivo (Twilio as backup), with call-audio recording
- Staff login and role-based access before any real customer data is stored (the demo intentionally has none)
- More flows: re-KYC, EMI reminders, missing-document follow-ups, insurance renewals
- More languages incl. low-resource ones (Tulu, Santali, Bodo) via AI4Bharat models
- Businesses describe new call flows by voice (flow builder)
- Per-language misheard-rate tracking to tune prompts

## Repository notes

- `astra-voice/` is the Round 2 prototype, written during the hackathon.
- CI ([`.github/workflows/ci.yml`](.github/workflows/ci.yml)) runs the tests and a fresh `docker compose up` with no `.env`, then completes a call through the API.
- [`docs/AUDIT_AND_PROGRESS.md`](docs/AUDIT_AND_PROGRESS.md) has the audit of the earlier prototype and build notes.
- `kyc-voice-lab/` is an earlier experiment (English-only, local Whisper) kept for reference. It is **not** used by `docker compose`. The tag `antigravity-prototype` marks its last state.
