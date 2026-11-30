"""KYC confirmation call as a small state machine.

Flow: consent -> date of birth (-> PAN last 4 on mismatch) -> read back name ->
read back address (-> capture + repeat back corrections) -> closing.

Error handling on every step:
  * unclear / irrelevant answer -> rephrase more simply (1st), yes/no or example
    options (2nd), hand off to a human (3rd)
  * silence -> "couldn't hear you" (1st), end and mark No answer (2nd)
  * "talk to a person" in any language -> immediate handoff
  * reply in another language, or "speak in Hindi" -> switch language
  * numbers, dates, digits and corrections are always repeated back

`start()` and `handle()` are pure: they take and return a plain dict state, so
they are easy to test and to store as JSON.
"""

from datetime import datetime, timezone

from . import nlu
from .prompts import LANGS, join, line

STATUS_IN_PROGRESS = "In progress"
STATUS_COMPLETED = "Completed"
STATUS_NEEDS_HUMAN = "Needs human"
STATUS_NO_ANSWER = "No answer"
STATUS_REFUSED = "Refused"

YES_NO_STEPS = {"consent", "confirm_name", "confirm_address", "confirm_correction"}
LOW_CONFIDENCE = 0.4
MAX_FAILS = 3
MAX_REPEATS = 3          # "say that again?" requests before they count as unclear
MAX_TEXT = 500           # ignore anything beyond this many characters of one answer


def _now() -> str:
    return datetime.now(timezone.utc).isoformat(timespec="seconds")


def new_state(lang: str) -> dict:
    return {
        "step": "consent",
        "lang": lang if lang in LANGS else "en",
        "fails": 0,
        "silences": 0,
        "corr_tries": 0,
        "repeats": 0,
        "pending_field": None,
        "pending_value": None,
        "consent_at": None,
        "verification": "not reached",
        "dob_heard": None,
        "pan_heard": None,
        "fields": {"name": "not reached", "address": "not reached"},
        "corrections": [],
        "status": STATUS_IN_PROGRESS,
        "ended": False,
        "ended_reason": None,
    }


class Call:
    """Wraps a state dict plus the customer record for one turn of processing."""

    def __init__(self, state: dict, customer: dict, business: str):
        self.s = state
        self.c = customer
        self.business = business

    # ------------------------------------------------------------ helpers
    def L(self, key: str, **kw) -> dict:
        return line(key, self.s["lang"], name=self.c["name"], business=self.business, **kw)

    def ask(self) -> dict:
        step = self.s["step"]
        if step == "consent":
            return self.L("consent_ask")
        if step == "dob":
            return self.L("dob_ask")
        if step == "pan":
            return self.L("pan_ask")
        if step == "confirm_name":
            return self.L("confirm_name", value=self.c["name"])
        if step == "confirm_address":
            return self.L("confirm_address", value=self.c["address"])
        if step == "capture_name":
            return self.L("ask_correct_name")
        if step == "capture_address":
            return self.L("ask_correct_address")
        if step == "confirm_correction":
            return self.L("correction_repeat", value=self.s["pending_value"])
        return self.L("thanks")

    def goto(self, step: str) -> None:
        self.s["step"] = step
        self.s["fails"] = 0

    def end(self, status: str, utterance: dict, reason: str) -> dict:
        self.s.update(status=status, ended=True, ended_reason=reason, step="ended")
        return utterance

    def unclear(self) -> dict:
        self.s["fails"] += 1
        fails, step = self.s["fails"], self.s["step"]
        if fails >= MAX_FAILS:
            return self.end(STATUS_NEEDS_HUMAN, self.L("too_many"), f"3 unclear answers at '{step}'")
        if fails == 1:
            simpler = {"consent": "consent_ask", "dob": "dob_rephrase", "pan": "pan_rephrase"}
            if step in simpler:
                return join(self.L("unclear"), self.L(simpler[step]))
            return join(self.L("unclear"), self.ask())
        # second failure: offer closed options
        if step in YES_NO_STEPS:
            return join(self.ask(), self.L("yesno_only"))
        if step == "dob":
            return self.L("dob_options")
        if step == "pan":
            return self.L("pan_options")
        return join(self.L("unclear"), self.ask())

    # ------------------------------------------------------------ steps
    def on_consent(self, text: str) -> tuple[dict, str]:
        yn = nlu.yes_no(text)
        if yn == "yes":
            self.s["consent_at"] = _now()
            self.goto("dob")
            return join(self.L("thanks"), self.L("dob_ask")), "Consent given"
        if yn == "no":
            return self.end(STATUS_REFUSED, self.L("refused"), "Customer declined consent"), "Consent refused"
        return self.unclear(), "Unclear"

    def on_dob(self, text: str) -> tuple[dict, str]:
        result, heard = nlu.check_dob(text, self.c["date_of_birth"])
        if result == "unclear" or heard is None:
            return self.unclear(), "Date of birth unclear"
        self.s["dob_heard"] = heard["en"] if isinstance(heard, dict) else heard
        said = self.L("heard", value=heard)
        if result == "match":
            self.s["verification"] = "Passed (date of birth)"
            self.goto("confirm_name")
            self.s["fields"]["name"] = "pending"
            return join(said, self.L("match"), self.ask()), f"DOB heard {self.s['dob_heard']}: match"
        self.goto("pan")
        return join(said, self.L("no_match"), self.L("pan_ask")), f"DOB heard {self.s['dob_heard']}: mismatch"

    def on_pan(self, text: str) -> tuple[dict, str]:
        result, heard = nlu.check_pan_last4(text, self.c["pan_last4"])
        if result == "unclear" or heard is None:
            return self.unclear(), "PAN digits unclear"
        self.s["pan_heard"] = heard
        said = self.L("heard", value=heard)
        if result == "match":
            self.s["verification"] = "Passed (PAN last 4, after DOB mismatch)"
            self.goto("confirm_name")
            self.s["fields"]["name"] = "pending"
            return join(said, self.L("match"), self.ask()), f"PAN heard {heard}: match"
        self.s["verification"] = "Failed (DOB and PAN mismatch)"
        utt = self.end(STATUS_NEEDS_HUMAN, join(said, self.L("verify_failed")), "Identity check failed twice")
        return utt, f"PAN heard {heard}: mismatch"

    def on_confirm_field(self, field: str, text: str) -> tuple[dict, str]:
        yn = nlu.yes_no(text)
        if yn is None and nlu.same_as_record(text, self.c[field]):
            yn = "yes"  # customer repeated the value on record
        if yn == "yes":
            self.s["fields"][field] = "confirmed"
            return self.next_field(field), f"{field.title()} confirmed"
        if yn == "no":
            content = nlu.correction_content(text)
            if len(content) >= 3:
                return self.propose_correction(field, content), f"{field.title()} correction offered: {content}"
            self.goto(f"capture_{field}")
            return self.ask(), f"{field.title()} marked wrong"
        return self.unclear(), "Unclear"

    def on_capture(self, field: str, text: str) -> tuple[dict, str]:
        content = nlu.correction_content(text)
        if len(content) < 2:
            return self.unclear(), "Correction unclear"
        return self.propose_correction(field, content), f"{field.title()} correction offered: {content}"

    def propose_correction(self, field: str, value: str) -> dict:
        self.s["corr_tries"] += 1
        if self.s["corr_tries"] > MAX_FAILS:
            return self.end(STATUS_NEEDS_HUMAN, self.L("too_many"), f"Could not capture {field} correction")
        self.s["pending_field"], self.s["pending_value"] = field, value
        self.goto("confirm_correction")
        return self.ask()

    def on_confirm_correction(self, text: str) -> tuple[dict, str]:
        field = self.s["pending_field"]
        yn = nlu.yes_no(text)
        if yn == "yes":
            self.s["corrections"].append({
                "field": field,
                "old": self.c[field],
                "new": self.s["pending_value"],
                "at": _now(),
                "status": "Flagged for staff review",
            })
            self.s["fields"][field] = "corrected"
            value = self.s["pending_value"]
            self.s.update(pending_field=None, pending_value=None)
            return join(self.L("correction_saved"), self.next_field(field)), f"Correction confirmed: {value}"
        if yn == "no":
            content = nlu.correction_content(text)
            if len(content) >= 3:
                return self.propose_correction(field, content), f"Correction re-stated: {content}"
            self.goto(f"capture_{field}")
            return self.ask(), "Repeat-back rejected"
        return self.unclear(), "Unclear"

    def next_field(self, field: str) -> dict:
        self.s["corr_tries"] = 0
        if field == "name":
            self.goto("confirm_address")
            self.s["fields"]["address"] = "pending"
            return self.ask()
        key = "closing_corrections" if self.s["corrections"] else "closing_ok"
        return self.end(STATUS_COMPLETED, self.L(key), "All steps completed")

    # ------------------------------------------------------------ turn
    def handle(self, text: str, confidence: float | None, silence: bool) -> tuple[dict, str]:
        s = self.s
        s.setdefault("repeats", 0)
        text = (text or "")[:MAX_TEXT]
        if s["ended"]:
            return self.L("thanks"), "Call already ended"

        if silence or not (text or "").strip():
            s["silences"] += 1
            if s["silences"] >= 2:
                return self.end(STATUS_NO_ANSWER, self.L("no_answer_end"), "No response twice; retry later"), "Silence"
            return join(self.L("sorry_hear"), self.ask()), "Silence"
        s["silences"] = 0

        if nlu.wants_human(text):
            return self.end(STATUS_NEEDS_HUMAN, self.L("handoff"), "Customer asked for a person"), "Asked for a human"

        dictating = s["step"].startswith("capture_") or s["step"] == "confirm_correction"
        req = None if dictating else nlu.requested_lang(text)
        if req:
            s["lang"] = req
            return join(self.L("lang_switched"), self.ask()), f"Asked to switch to {req}"

        prefix = None
        detected = nlu.detect_lang(text)
        if detected and detected != s["lang"] and not dictating:
            s["lang"] = detected
            prefix = self.L("lang_switched")

        if nlu.wants_repeat(text) and s["repeats"] < MAX_REPEATS:
            s["repeats"] += 1
            utt = self.ask() if not prefix else join(prefix, self.ask())
            return utt, "Asked to repeat the question"

        if confidence is not None and 0 < confidence < LOW_CONFIDENCE:
            utt, note = self.unclear(), f"Low recognition confidence ({confidence:.2f})"
        else:
            step = s["step"]
            if step == "consent":
                utt, note = self.on_consent(text)
            elif step == "dob":
                utt, note = self.on_dob(text)
            elif step == "pan":
                utt, note = self.on_pan(text)
            elif step in ("confirm_name", "confirm_address"):
                utt, note = self.on_confirm_field(step.split("_")[1], text)
            elif step in ("capture_name", "capture_address"):
                utt, note = self.on_capture(step.split("_")[1], text)
            elif step == "confirm_correction":
                utt, note = self.on_confirm_correction(text)
            else:
                utt, note = self.unclear(), "Unknown step"

        if prefix:
            utt = join(prefix, utt)
            note += f" (switched to {s['lang']})"
        return utt, note


def start(customer: dict, business: str) -> tuple[dict, dict]:
    state = new_state(customer.get("language", "en"))
    call = Call(state, customer, business)
    return state, join(call.L("greeting"), call.L("consent_ask"))


def handle(state: dict, customer: dict, business: str, text: str,
           confidence: float | None = None, silence: bool = False) -> tuple[dict, dict, str]:
    call = Call(state, customer, business)
    utt, note = call.handle(text, confidence, silence)
    return call.s, utt, note
