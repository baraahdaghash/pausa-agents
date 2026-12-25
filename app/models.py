"""Data models for inquiries (US-1, US-2) and classification results (US-3)."""

from enum import StrEnum

from pydantic import BaseModel, EmailStr, Field


class Channel(StrEnum):
    WEB = "web"
    EMAIL = "email"


class Category(StrEnum):
    QUOTE = "quote"  # הצעת מחיר
    MAINTENANCE = "maintenance"  # תחזוקה
    GENERAL = "general"  # שאלה כללית
    URGENT = "urgent"  # דחוף


class WebInquiry(BaseModel):
    """What a lead fills in the website form (US-1)."""

    name: str = Field(min_length=2, max_length=100)
    email: EmailStr
    phone: str | None = Field(default=None, max_length=20, pattern=r"^[0-9+\- ]*$")
    message: str = Field(min_length=5, max_length=5000)


class Classification(BaseModel):
    category: Category
    confidence: float = Field(ge=0.0, le=1.0)


class RoutingDecision(BaseModel):
    queue: str  # quote_agent / maintenance / general_agent / human
    needs_human: bool
    notify: str | None = None  # email address to notify, if any
    reply_to_lead: str  # first reply shown/sent to the lead
