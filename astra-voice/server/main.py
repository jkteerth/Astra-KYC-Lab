"""Astra Voice — FastAPI app serving the API (/api/*) and the web UI (/)."""

import csv
import io
import json
import logging
import os
import re
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import Depends, FastAPI, File, Form, HTTPException, UploadFile
from fastapi.responses import JSONResponse, PlainTextResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel
from sqlalchemy.orm import Session

from . import dialogue, providers
from .db import Call, Customer, SessionLocal, Turn, init_db, reset
from .prompts import LANG_NAMES, LANGS, SPEECH_LOCALES

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")
log = logging.getLogger("astra")

BUSINESS_NAME = os.getenv("BUSINESS_NAME", "Astra Finance")
WEB_DIR = Path(__file__).resolve().parent.parent / "web"

MAX_CSV_BYTES = 1024 * 1024
MAX_CSV_ROWS = 1000


@asynccontextmanager
async def lifespan(_app: FastAPI):
    init_db()
    st = providers.status()
    log.info("Astra Voice ready on port 3000. Voice provider: %s (requested %s)", st["active"], st["requested"])
    for w in st["warnings"]:
        log.warning(w)
    yield


app = FastAPI(title="Astra Voice", version="1.0.0", lifespan=lifespan)


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def _iso(dt: datetime | None) -> str | None:
    if dt is None:
        return None
    if dt.tzinfo is None:
        dt = dt.replace(tzinfo=timezone.utc)
    return dt.isoformat(timespec="seconds")


# ------------------------------------------------------------------ system
@app.get("/api/health")
def health():
    return {"ok": True}


@app.get("/api/config")
def config():
    return {
        "business_name": BUSINESS_NAME,
        "provider": providers.status(),
        "languages": [{"code": c, "name": LANG_NAMES[c], "locale": SPEECH_LOCALES[c]} for c in LANGS],
    }


# ------------------------------------------------------------------ customers
def _customer_out(c: Customer) -> dict:
    last = c.calls[0] if c.calls else None
    corrections = len(last.state.get("corrections", [])) if last else 0
    return {
        "id": c.id, "name": c.name, "phone": c.phone, "language": c.language,
        "date_of_birth": c.date_of_birth, "pan_last4": c.pan_last4, "address": c.address,
        "purpose": c.purpose, "status": c.status,
        "last_call": {"id": last.id, "status": last.status, "started_at": _iso(last.started_at),
                      "corrections": corrections} if last else None,
        "call_count": len(c.calls),
    }


@app.get("/api/customers")
def list_customers(db: Session = Depends(get_db)):
    return [_customer_out(c) for c in db.query(Customer).order_by(Customer.created_at, Customer.name).all()]


@app.get("/api/customers/{customer_id}")
def get_customer(customer_id: str, db: Session = Depends(get_db)):
    cust = db.get(Customer, customer_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    return _customer_out(cust)


_LANG_ALIASES = {"kannada": "kn", "hindi": "hi", "english": "en", **{c: c for c in LANGS}}


def _parse_dob(value: str) -> str | None:
    value = value.strip()
    for pat, order in ((r"^(\d{4})-(\d{1,2})-(\d{1,2})$", "ymd"), (r"^(\d{1,2})[-/.](\d{1,2})[-/.](\d{4})$", "dmy")):
        m = re.match(pat, value)
        if m:
            a, b, c = m.groups()
            y, mo, d = (a, b, c) if order == "ymd" else (c, b, a)
            try:
                return datetime(int(y), int(mo), int(d)).strftime("%Y-%m-%d")
            except ValueError:
                return None
    return None


@app.post("/api/customers/upload")
async def upload_customers(file: UploadFile = File(...), db: Session = Depends(get_db)):
    data = await file.read(MAX_CSV_BYTES + 1)
    if len(data) > MAX_CSV_BYTES:
        raise HTTPException(413, "CSV is larger than 1 MB")
    raw = data.decode("utf-8-sig", errors="replace")
    reader = csv.DictReader(io.StringIO(raw))
    required = {"name", "phone", "language", "date_of_birth", "pan_last4", "address"}
    headers = {h.strip().lower() for h in (reader.fieldnames or [])}
    if not required <= headers:
        raise HTTPException(400, f"CSV must have columns: {', '.join(sorted(required))}")
    added, errors = 0, []
    for i, row in enumerate(reader, start=2):
        if added >= MAX_CSV_ROWS:
            errors.append(f"Stopped after {MAX_CSV_ROWS} rows")
            break
        row = {k.strip().lower(): (v or "").strip() for k, v in row.items() if k}
        lang = _LANG_ALIASES.get(row["language"].lower())
        dob = _parse_dob(row["date_of_birth"])
        pan = re.sub(r"\D", "", row["pan_last4"])[-4:]
        if not row["name"] or not lang or not dob or len(pan) != 4 or not row["address"]:
            errors.append(f"Row {i}: check name, language (kn/hi/en), date_of_birth (YYYY-MM-DD) and 4-digit pan_last4")
            continue
        db.add(Customer(name=row["name"], phone=row["phone"], language=lang, date_of_birth=dob,
                        pan_last4=pan, address=row["address"],
                        purpose=row.get("purpose") or "KYC confirmation"))
        added += 1
    db.commit()
    return {"added": added, "errors": errors[:20]}


@app.post("/api/demo/reset")
def demo_reset(db: Session = Depends(get_db)):
    reset(db)
    return {"ok": True}


# ------------------------------------------------------------------ calls
class StartCall(BaseModel):
    customer_id: str
    language: str | None = None


class TurnIn(BaseModel):
    text: str = ""
    confidence: float | None = None
    silence: bool = False


def _reply(call: Call, utt: dict, note: str | None = None) -> dict:
    s = call.state
    return {
        "note": note,
        "call_id": call.id,
        "say": utt,
        "lang": s["lang"],
        "locale": SPEECH_LOCALES[s["lang"]],
        "step": s["step"],
        "ended": s["ended"],
        "status": s["status"],
    }


def _add_turn(db: Session, call: Call, speaker: str, text: str, text_en: str | None,
              lang: str, step: str | None, confidence: float | None = None) -> None:
    seq = len(call.turns) + 1
    call.turns.append(Turn(seq=seq, speaker=speaker, text=text, text_en=text_en, lang=lang, step=step,
                           confidence=None if confidence is None else f"{confidence:.2f}"))


def _finish(call: Call) -> None:
    s = call.state
    call.status = s["status"]
    if s["ended"]:
        call.ended_at = datetime.now(timezone.utc)
        call.customer.status = s["status"]


def _get_call(db: Session, call_id: str) -> Call:
    call = db.get(Call, call_id)
    if not call:
        raise HTTPException(404, "Call not found")
    return call


@app.post("/api/calls")
def start_call(body: StartCall, db: Session = Depends(get_db)):
    cust = db.get(Customer, body.customer_id)
    if not cust:
        raise HTTPException(404, "Customer not found")
    info = cust.as_engine_dict()
    if body.language in LANGS:
        info["language"] = body.language
    state, utt = dialogue.start(info, BUSINESS_NAME)
    call = Call(customer=cust, provider=providers.status()["active"])
    call.state = state
    db.add(call)
    _add_turn(db, call, "agent", utt["text"], utt["en"], state["lang"], state["step"])
    db.commit()
    return _reply(call, utt)


@app.post("/api/calls/{call_id}/turn")
def call_turn(call_id: str, body: TurnIn, db: Session = Depends(get_db)):
    call = _get_call(db, call_id)
    state = call.state
    if state.get("ended"):
        raise HTTPException(409, "Call has already ended")
    lang_before, step_before = state["lang"], state["step"]
    state, utt, note = dialogue.handle(state, call.customer.as_engine_dict(), BUSINESS_NAME,
                                       body.text, body.confidence, body.silence)
    heard = "(silence)" if body.silence or not body.text.strip() else body.text.strip()
    _add_turn(db, call, "customer", heard, note, lang_before, step_before, body.confidence)
    _add_turn(db, call, "agent", utt["text"], utt["en"], state["lang"], state["step"])
    call.state = state
    _finish(call)
    db.commit()
    return _reply(call, utt, note)


@app.post("/api/calls/{call_id}/hangup")
def hangup(call_id: str, db: Session = Depends(get_db)):
    call = _get_call(db, call_id)
    state = call.state
    if not state.get("ended"):
        state.update(ended=True, status=dialogue.STATUS_NO_ANSWER, step="ended",
                     ended_reason="Call ended before completion; retry later")
        call.state = state
        _finish(call)
        db.commit()
    return {"status": call.status}


def _record(call: Call) -> dict:
    s, c = call.state, call.customer
    dur = None
    if call.ended_at and call.started_at:
        dur = round((call.ended_at.replace(tzinfo=None) - call.started_at.replace(tzinfo=None)).total_seconds())

    def field(name: str) -> dict:
        corr = next((x for x in s.get("corrections", []) if x["field"] == name), None)
        return {"on_record": getattr(c, name), "result": s.get("fields", {}).get(name),
                "corrected_to": corr["new"] if corr else None}

    return {
        "call_id": call.id,
        "business": BUSINESS_NAME,
        "customer": {"id": c.id, "name": c.name, "phone": c.phone, "language": c.language, "purpose": c.purpose},
        "status": call.status,
        "ended_reason": s.get("ended_reason"),
        "started_at": _iso(call.started_at),
        "ended_at": _iso(call.ended_at),
        "duration_seconds": dur,
        "voice_provider": call.provider,
        "final_language": s.get("lang"),
        "consent": {"given": bool(s.get("consent_at")), "at": s.get("consent_at")},
        "verification": {"result": s.get("verification"), "dob_heard": s.get("dob_heard"),
                         "pan_heard": s.get("pan_heard")},
        "fields": {"name": field("name"), "address": field("address")},
        "corrections": s.get("corrections", []),
        "transcript": [{"seq": t.seq, "at": _iso(t.at), "speaker": t.speaker, "lang": t.lang, "step": t.step,
                        "text": t.text, "english": t.text_en, "confidence": t.confidence} for t in call.turns],
        "disclaimer": "Recorded confirmation and follow-up layer. Does not replace SEBI in-person verification (IPV) or official KYC.",
    }


@app.get("/api/calls/{call_id}")
def get_call(call_id: str, db: Session = Depends(get_db)):
    return _record(_get_call(db, call_id))


@app.get("/api/calls/{call_id}/download")
def download_call(call_id: str, format: str = "json", db: Session = Depends(get_db)):
    rec = _record(_get_call(db, call_id))
    name = f"astra-call-{call_id}"
    if format == "txt":
        lines = [
            f"Astra Voice call record: {rec['business']}",
            f"Call ID: {rec['call_id']}",
            f"Customer: {rec['customer']['name']} ({rec['customer']['phone']}), language {rec['customer']['language']}",
            f"Started: {rec['started_at']}   Ended: {rec['ended_at']}   Duration: {rec['duration_seconds']} s",
            f"Final status: {rec['status']} ({rec['ended_reason']})",
            f"Consent: {'given at ' + rec['consent']['at'] if rec['consent']['given'] else 'not given'}",
            f"Verification: {rec['verification']['result']}",
            f"Name: {rec['fields']['name']['result']}" + (f" -> {rec['fields']['name']['corrected_to']}" if rec['fields']['name']['corrected_to'] else ""),
            f"Address: {rec['fields']['address']['result']}" + (f" -> {rec['fields']['address']['corrected_to']}" if rec['fields']['address']['corrected_to'] else ""),
            "", "Transcript:",
        ]
        for t in rec["transcript"]:
            who = "AGENT" if t["speaker"] == "agent" else "CUSTOMER"
            lines.append(f"[{t['at']}] {who} ({t['lang']}): {t['text']}")
            if t["english"] and t["english"] != t["text"]:
                lines.append(f"    EN: {t['english']}")
        lines += ["", rec["disclaimer"]]
        return PlainTextResponse("\n".join(lines), headers={"Content-Disposition": f'attachment; filename="{name}.txt"'})
    return JSONResponse(json.loads(json.dumps(rec, ensure_ascii=False)),
                        headers={"Content-Disposition": f'attachment; filename="{name}.json"'})


# ------------------------------------------------------------------ provider proxy (optional, key-gated)
MAX_STT_BYTES = 5 * 1024 * 1024


class TTSIn(BaseModel):
    text: str
    lang: str = "en"
    call_id: str


def _require_call(db: Session, call_id: str) -> None:
    """Provider proxy is only for real calls, so the paid key can't be used as an open relay."""
    if not call_id or not db.get(Call, call_id):
        raise HTTPException(403, "Unknown call")


@app.post("/api/tts")
async def tts(body: TTSIn, db: Session = Depends(get_db)):
    if providers.status()["active"] != "sarvam":
        raise HTTPException(503, "Sarvam key not set; the browser voice is used instead.")
    _require_call(db, body.call_id)
    try:
        return await providers.sarvam_tts(body.text[:600], body.lang)
    except Exception as e:  # never crash the call on provider failure
        log.warning("TTS provider error: %s", e)
        raise HTTPException(502, "Voice provider unavailable")


@app.post("/api/stt")
async def stt(audio: UploadFile = File(...), lang: str = Form(""), call_id: str = Form(""),
              db: Session = Depends(get_db)):
    if providers.status()["active"] != "sarvam":
        raise HTTPException(503, "Sarvam key not set; the browser speech recognition is used instead.")
    _require_call(db, call_id)
    data = await audio.read(MAX_STT_BYTES + 1)
    if len(data) > MAX_STT_BYTES:
        raise HTTPException(413, "Audio too long")
    if not data:
        return {"transcript": "", "lang": None}
    try:
        return await providers.sarvam_stt(data, audio.filename or "speech.webm", audio.content_type or "audio/webm", lang)
    except Exception as e:
        log.warning("STT provider error: %s", e)
        raise HTTPException(502, "Speech provider unavailable")


# ------------------------------------------------------------------ web UI
app.mount("/", StaticFiles(directory=WEB_DIR, html=True), name="web")
