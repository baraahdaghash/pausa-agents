"""Integration tests: HTTP API + SQLite + classifier + router together (fake Claude)."""

from tests.conftest import FakeLLM
from tests.test_email_intake import raw

FORM = {"name": "דנה כהן", "email": "dana@example.com", "message": "אשמח להצעת מחיר לצילום אירוע"}
TOKEN = {"X-Intake-Token": "test-token"}


# US-1: web form
def test_form_page_is_served(make_client):
    client, _ = make_client()
    r = client.get("/")
    assert r.status_code == 200 and "פנייה ל-Pausa" in r.text


def test_health(make_client):
    client, _ = make_client()
    assert client.get("/health").json() == {"status": "ok"}


def test_web_inquiry_is_saved_and_classified(make_client, store):
    client, _ = make_client()
    r = client.post("/inquiries", json=FORM)
    assert r.status_code == 201
    row = store.get_inquiry(r.json()["id"])
    assert row["channel"] == "web"
    assert row["category"] == "quote" and row["queue"] == "quote_agent"


def test_web_inquiry_with_bad_email_is_rejected(make_client):
    client, _ = make_client()
    assert client.post("/inquiries", json={**FORM, "email": "not-an-email"}).status_code == 422


def test_web_inquiry_missing_message_is_rejected(make_client):
    client, _ = make_client()
    assert client.post("/inquiries", json={**FORM, "message": ""}).status_code == 422


# US-3 confirmation 2 + US-4: maintenance reaches the maintenance owner
def test_maintenance_inquiry_notifies_owner(make_client, store):
    client, _ = make_client(FakeLLM('{"category": "maintenance", "confidence": 0.9}'))
    r = client.post("/inquiries", json={**FORM, "message": "המצלמה שהתקנתם הפסיקה לעבוד"})
    assert store.get_inquiry(r.json()["id"])["queue"] == "maintenance"
    assert store.list_outbox()[0]["to_address"] == "maint@pausa.test"


# US-3 confirmation 3: not sure -> careful reply + human
def test_unsure_inquiry_gets_careful_reply(make_client, store):
    client, _ = make_client(FakeLLM('{"category": "general", "confidence": 0.3}'))
    r = client.post("/inquiries", json=FORM)
    assert "נציג יחזור אליך" in r.json()["reply"]
    assert store.get_inquiry(r.json()["id"])["needs_human"] == 1


# US-2: email intake
def test_email_inquiry_is_saved_with_auto_reply(make_client, store):
    client, _ = make_client()
    r = client.post("/intake/email", content=raw(), headers=TOKEN)
    assert r.status_code == 201
    row = store.get_inquiry(r.json()["id"])
    assert row["channel"] == "email" and row["subject"] == "הצעת מחיר"
    assert any(o["kind"] == "auto_reply" for o in store.list_outbox())


def test_email_intake_requires_token(make_client):
    client, _ = make_client()
    assert client.post("/intake/email", content=raw()).status_code == 401
    assert client.post("/intake/email", content=raw(), headers={"X-Intake-Token": "x"}).status_code == 401


def test_bad_email_returns_422(make_client):
    client, _ = make_client()
    assert client.post("/intake/email", content=raw(sender=""), headers=TOKEN).status_code == 422


def test_huge_email_returns_413(make_client):
    client, _ = make_client()
    assert client.post("/intake/email", content=b"x" * 300_000, headers=TOKEN).status_code == 413


def test_list_and_get_inquiries(make_client):
    client, _ = make_client()
    client.post("/inquiries", json=FORM)
    assert len(client.get("/inquiries").json()) == 1
    assert len(client.get("/inquiries", params={"queue": "quote_agent"}).json()) == 1
    assert client.get("/inquiries/999").status_code == 404
    assert client.get("/inquiries/1").json()["email"] == "dana@example.com"


def test_claude_down_inquiry_still_saved_for_human(make_client, store):
    client, _ = make_client(FakeLLM(fail=True))
    r = client.post("/inquiries", json=FORM)
    assert r.status_code == 201
    assert store.get_inquiry(r.json()["id"])["queue"] == "human"
