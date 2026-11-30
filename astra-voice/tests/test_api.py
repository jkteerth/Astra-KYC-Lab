import os
import tempfile

os.environ["DATABASE_PATH"] = os.path.join(tempfile.mkdtemp(), "test.db")
os.environ.pop("SARVAM_API_KEY", None)
os.environ["VOICE_PROVIDER"] = "sarvam"  # requested but no key -> must fall back, not crash

from fastapi.testclient import TestClient  # noqa: E402

from server.main import app  # noqa: E402


def client():
    return TestClient(app)


def test_ui_and_config_without_keys():
    with client() as c:
        assert "Astra Voice" in c.get("/").text
        cfg = c.get("/api/config").json()
        assert cfg["provider"]["active"] == "demo"
        assert cfg["provider"]["warnings"]
        assert c.post("/api/tts", json={"text": "hi", "lang": "en", "call_id": "x"}).status_code == 503


def test_full_call_and_record():
    with client() as c:
        cust = next(x for x in c.get("/api/customers").json() if x["name"] == "Ramesh Kumar")
        r = c.post("/api/calls", json={"customer_id": cust["id"]}).json()
        cid = r["call_id"]
        assert r["lang"] == "kn" and r["locale"] == "kn-IN"
        for text in ["ಹೌದು", "12 ಜೂನ್ 1978", "ಹೌದು", "ಇಲ್ಲ, 21 MG Road, Hubli", "ಹೌದು"]:
            r = c.post(f"/api/calls/{cid}/turn", json={"text": text, "confidence": 0.9}).json()
        assert r["ended"] and r["status"] == "Completed"

        rec = c.get(f"/api/calls/{cid}").json()
        assert rec["consent"]["given"]
        assert rec["fields"]["address"]["corrected_to"] == "21 MG Road, Hubli"
        assert len(rec["transcript"]) == 11
        assert c.get(f"/api/calls/{cid}/download?format=txt").status_code == 200

        listed = next(x for x in c.get("/api/customers").json() if x["id"] == cust["id"])
        assert listed["status"] == "Completed" and listed["last_call"]["corrections"] == 1
        assert c.post(f"/api/calls/{cid}/turn", json={"text": "yes"}).status_code == 409


def test_hangup_and_csv_upload():
    with client() as c:
        cust = c.get("/api/customers").json()[0]
        cid = c.post("/api/calls", json={"customer_id": cust["id"]}).json()["call_id"]
        assert c.post(f"/api/calls/{cid}/hangup").json()["status"] == "No answer"

        csv = "name,phone,language,date_of_birth,pan_last4,address\nTest User,+91 1,Kannada,12/06/1978,4821,Hubli\nBad,,xx,,,\n"
        r = c.post("/api/customers/upload", files={"file": ("c.csv", csv, "text/csv")}).json()
        assert r["added"] == 1 and len(r["errors"]) == 1
        assert c.post("/api/demo/reset").json()["ok"]
