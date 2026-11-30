# §5 Audit — existing Antigravity prototype (29 Nov 2026, ~11 pm IST)

> Companion to HACKATHON_CONTEXT.md §5. Nothing was changed in the code during this audit.

## 1. What it does today
- **Repo:** git root is `KYC - V1/` → remote `github.com/prajwalskandas31-sudo/Astra-KYC-Lab`. App lives in `kyc-voice-lab/`.
- **Backend:** FastAPI + SQLAlchemy 2 + SQLite (`backend/app/main.py`). Creates tables + seeds 5 customers on startup. REST API at `/api/v1` (customers, sessions, answers upload, transcribe, complete, results, dashboard stats, demo reset).
- **Frontend:** Next.js 14 + Tailwind (`frontend/src/app`). Pages: dashboard, customers, new session, call simulator `sessions/[id]` (1,223 lines), results/audit report, session list.
- **Call flow:** fixed 6-question English questionnaire (`core/questionnaire.py`): "Am I speaking with X?", DOB, city, postal code, email, account ref. Browser records audio (MediaRecorder + AnalyserNode silence detection at 1.3 s) → uploads webm → backend ffmpeg → faster-whisper → deterministic normaliser/matcher (`verification_service.py`) → MATCH/MISMATCH/NEEDS_CLARIFICATION → retry up to 3.
- **TTS:** browser `speechSynthesis`, `en-IN` only.
- ~4,900 lines total (backend ~2,000, frontend ~2,900).

## 2. Local models
- **faster-whisper `base.en`** (~141 MB, CPU, int8). **English-only model: it can't transcribe Kannada or Hindi at all.** That's the main reason it can't serve the persona.
- Lazy-loaded on first transcription and **downloaded from HuggingFace at runtime** (needs internet). Requires **ffmpeg** on PATH.
- No local TTS model (browser TTS is used).

## 3. Docker
- **No Dockerfile, no docker-compose.yml.** Startup is `start-dev.ps1` (Windows-only, two processes, ports 3000 + 8000).
- Frontend calls `NEXT_PUBLIC_API_BASE_URL` (default `http://localhost:8000`) and needs a proxy/one-port setup for compose.

## 4. Keys / external APIs
- **No API keys anywhere.** Starts with no `.env` (all settings have defaults). The only external call is the HF model download on first transcription.

## 5. Bugs found
- **CRITICAL (uncommitted working-copy change):** `speech_service.py` `transcribe_audio` computes `rtf = elapsed / audio_duration` **before** `elapsed` is assigned. That raises UnboundLocalError, which the new `except Exception` swallows, so **every non-silent transcription returns ""**. This probably explains much of the "not accurate" behaviour if testing happened after this edit.
- `backend/.venv` is broken (points to a moved Python install), so tests can't run as-is.
- 8 files have uncommitted changes (incl. a 1,161-line rewrite of the call page). Decide whether to commit before restructuring.

## 6. Gaps vs Round 2 spec (§2, §3)
| Requirement | Status |
|---|---|
| docker-compose, one port, no .env | ❌ missing |
| `.env.example` at root for every var | ⚠️ backend-only, whisper-centric |
| Customer fields: phone, language, pan_last4, address, purpose, status | ❌ has email/city/account_ref instead |
| Status values Pending/Completed/Needs human/No answer/Refused | ❌ uses VERIFIED/NOT_VERIFIED/etc. |
| Greeting + recorded **consent** step, Refused path | ❌ |
| DOB → PAN-last-4 fallback → Needs human | ⚠️ DOB only, no PAN fallback |
| Name/address **read-back** + correction capture + repeat-back | ❌ it asks the customer to recite data, doesn't read it back |
| Kannada / Hindi / code-mixed | ❌ English-only STT, TTS and matcher |
| Language switch, "talk to a person" handoff | ❌ |
| Re-ask / yes-no fallback after 2 / handoff after 3 | ⚠️ retry exists, no yes/no fallback, no handoff |
| Silence → re-prompt, 2 silences → end + retry | ⚠️ silence ends the turn; no silence counter |
| Call record: turn transcript, consent timestamp, corrections, download | ⚠️ per-answer audit + JSON export exist; no consent or corrections |
| SQLite | ✅ |
| Seed demo data | ✅ (needs new fields) |

## 7. Recommendation: **restructure on the same skeleton** (not a blind rewrite, not a light extend)
**Keep:** FastAPI + SQLite + seed-on-startup pattern, Next.js/Tailwind shell + dashboard styling, date/number normalisation helpers (extend with kn/hi number words), results page as the base for the call record view.

**Replace:**
1. **Data model:** new `Customer` fields per §3, plus a `Call` with `CallTurn` rows (speaker, text, lang, timestamp), `consent_at`, `corrections`, `status`.
2. **Dialogue engine:** a Python state machine (consent → identity(DOB→PAN) → read-back name → address → close) with per-step failure counters, yes/no fallback, silence counter, handoff and language-switch intents in kn/hi/en. Endpoint: `POST /calls/{id}/turn {text, confidence, lang}` → `{say, lang, state, done}`. Pure-Python logic is easy to unit-test.
3. **Voice I/O (demo default):** browser Web Speech API, `SpeechRecognition` (kn-IN / hi-IN / en-IN) + `speechSynthesis`. Frontend sends **text**, not audio. Faster-whisper and ffmpeg leave the default image.
4. **Providers:** `VOICE_PROVIDER=demo|sarvam|local`. `local` = existing whisper (swap to multilingual `small`/IndicConformer later), and it's optional. Missing key → banner + fall back to demo.
5. **Docker:** `docker-compose.yml` at git root. Backend (python-slim, no ffmpeg/whisper) + frontend (`next start`) with Next `rewrites` proxying `/api/*` → `backend:8000`, so judges only open **:3000**.

**Why not just extend:** the current flow inverts the spec (it quizzes the customer instead of reading back details), it can't handle the target languages at the STT layer, and the audio upload + server STT path is the heaviest, least reliable part for an unknown judge machine. Reusing the skeleton keeps tonight's work to the dialogue engine + Docker, which is what's scored.

---

# §6 Progress (30 Nov 2026, ~7:15 am IST)

**Decision taken:** restructure. New app in `astra-voice/` (FastAPI + SQLite + vanilla HTML/JS, single container on :3000). Old prototype left in `kyc-voice-lab/` (unused by compose; tag `antigravity-prototype`). The Windows folder lock prevented moving it to `legacy/`.

Done and verified:
- [x] `docker compose up --build` from a **fresh clone**, no `.env`, no keys → dashboard on :3000 (image ~236 MB, starts in seconds)
- [x] Dashboard: 7 seeded customers (kn/hi/en), status pills, stats, CSV upload, reset, record links
- [x] Call screen: consent → DOB → PAN fallback → name read-back → address read-back → correction repeat-back → close (tested end to end in a browser via typed fallback)
- [x] Error handling: rephrase / yes-no options / 3-strike handoff, silence ×2 → No answer, "talk to a person" in kn/hi/en, language switch (reply-based + explicit), low-confidence re-ask, hang-up
- [x] Romanised Kannada/Hindi spoken via an Indian-English voice when the browser lacks a native voice (captions stay in native script)
- [x] Call record page + JSON/TXT download (transcript original + English, consent time, verification, corrections)
- [x] Optional Sarvam STT/TTS behind `VOICE_PROVIDER=sarvam` + key; "Key not set" banner + demo fallback otherwise
- [x] 53 pytest tests passing (`astra-voice/tests`)
- [x] README, `.env.example`, `.gitattributes`

Still to do (humans):
- [ ] **Live mic test in Chrome** with a real Kannada/Hindi speaker (not yet tested with real speech; headless browser can't)
- [ ] Sarvam path is untested without a key. Test it if a key is available, else leave on demo
- [ ] Push to GitHub, then fresh-clone test on a **different machine**
- [ ] ≤3-min YouTube demo, pitch deck PDF, submit by ~9 pm

## Hardening pass (30 Nov 2026, ~7:45 am IST)
- Voice: continuous listening with end-of-speech detection; async voice loading; captions-only mode when TTS is silent; full-prompt skip; network retry; en-IN fallback for unsupported locales; insecure-origin and blocked-mic banners; Sarvam STT sends WAV.
- Conversation: repeat requests ("what?", "ಏನಂದ್ರಿ", "क्या?") don't count as failures; safer handoff detection; Hindi/Kannada numbers 11-31 and 2-digit years; repeating the record value = yes; no language switch while dictating; DOB/PAN anti-guessing.
- App: tab close saves the call; clean hang-up; two-click reset; CSV limits; configurable PORT.
- Verified: 64 tests; browser runs (typed full flow, real silence path, hang-up, tab close, mobile); fresh-clone `docker compose up` (no .env) + restart persistence + PORT override; GitHub Actions CI green.
- Still human-only: live mic test with real Kannada/Hindi speakers in Chrome and Edge.
