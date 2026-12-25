"""Pausa intake service: web form (US-1), email intake (US-2), classification (US-3), routing (US-4)."""

import hmac
import os
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Request
from fastapi.responses import FileResponse

from app.classifier import AnthropicClient, LLMClient, classify
from app.config import Settings, load_settings
from app.email_intake import EmailParseError, parse_email
from app.models import Channel, WebInquiry
from app.router import route
from app.storage import Store

STATIC = Path(__file__).parent / "static"
MAX_EMAIL_BYTES = 200_000


def create_app(
    store: Store | None = None, client: LLMClient | None = None, settings: Settings | None = None
) -> FastAPI:
    settings = settings or load_settings()
    store = store or Store(settings.db_path)
    app = FastAPI(title="Pausa intake")
    app.state.client = client

    def get_client() -> LLMClient:
        if app.state.client is None:  # created lazily so tests never need an API key
            app.state.client = AnthropicClient(settings.classifier_model)  # pragma: no cover
        return app.state.client

    def process(inquiry_id: int, message: str, subject: str | None, llm: LLMClient):
        result = classify(llm, message, subject)
        decision = route(result, settings)
        store.set_routing(
            inquiry_id, result.category.value, result.confidence, decision.queue, decision.needs_human
        )
        if decision.notify:
            store.add_notification(inquiry_id, decision.notify, f"new_{decision.queue}")
        return result, decision

    @app.get("/")
    def form_page():
        return FileResponse(STATIC / "form.html")

    @app.get("/health")
    def health():
        return {"status": "ok"}

    @app.post("/inquiries", status_code=201)
    def create_inquiry(body: WebInquiry, llm: LLMClient = Depends(get_client)):
        inquiry_id = store.add_inquiry(
            Channel.WEB.value, body.email, body.message, name=body.name, phone=body.phone
        )
        _, decision = process(inquiry_id, body.message, None, llm)
        return {"id": inquiry_id, "reply": decision.reply_to_lead}

    @app.post("/intake/email", status_code=201)
    async def intake_email(
        request: Request, x_intake_token: str = Header(default=""), llm: LLMClient = Depends(get_client)
    ):
        expected = os.getenv("PAUSA_INTAKE_TOKEN", "")
        if not expected or not hmac.compare_digest(x_intake_token, expected):
            raise HTTPException(status_code=401, detail="unauthorized")
        raw = await request.body()
        if len(raw) > MAX_EMAIL_BYTES:
            raise HTTPException(status_code=413, detail="email too large")
        try:
            parsed = parse_email(raw)
        except EmailParseError as exc:
            raise HTTPException(status_code=422, detail=str(exc)) from exc
        inquiry_id = store.add_inquiry(
            Channel.EMAIL.value, parsed.email, parsed.message, name=parsed.name, subject=parsed.subject
        )
        _, decision = process(inquiry_id, parsed.message, parsed.subject, llm)
        store.add_notification(inquiry_id, parsed.email, "auto_reply")
        return {"id": inquiry_id, "queue": decision.queue}

    @app.get("/inquiries")
    def list_inquiries(queue: str | None = None):
        # Sprint 1: internal only. Login for the dashboard comes with NFR-1 (sprint 3).
        return store.list_inquiries(queue)

    @app.get("/inquiries/{inquiry_id}")
    def get_inquiry(inquiry_id: int):
        row = store.get_inquiry(inquiry_id)
        if row is None:
            raise HTTPException(status_code=404, detail="not found")
        return row

    return app


app = create_app() if os.getenv("PAUSA_AUTOSTART", "1") == "1" else None
