"""US-4 (and the human-escalation part of US-3): decide where a classified inquiry goes."""

from app.config import Settings
from app.models import Category, Classification, RoutingDecision

CAREFUL_REPLY = "קיבלנו את פנייתך, נציג יחזור אליך בהקדם."
QUOTE_REPLY = "קיבלנו את בקשתך להצעת מחיר. נחזור אליך עם הצעה בהקדם."
MAINTENANCE_REPLY = "קיבלנו את הפנייה בנושא התחזוקה והעברנו אותה לאחראי התחזוקה."
GENERAL_REPLY = "קיבלנו את שאלתך, נחזור אליך עם תשובה בהקדם."


def route(result: Classification, settings: Settings) -> RoutingDecision:
    # Not sure, or urgent/complaint: a person handles it. We never guess.
    if result.confidence < settings.confidence_threshold or result.category == Category.URGENT:
        return RoutingDecision(
            queue="human",
            needs_human=True,
            notify=settings.human_queue_email,
            reply_to_lead=CAREFUL_REPLY,
        )
    if result.category == Category.MAINTENANCE:
        return RoutingDecision(
            queue="maintenance",
            needs_human=True,
            notify=settings.maintenance_email,
            reply_to_lead=MAINTENANCE_REPLY,
        )
    if result.category == Category.QUOTE:
        return RoutingDecision(queue="quote_agent", needs_human=False, reply_to_lead=QUOTE_REPLY)
    return RoutingDecision(queue="general_agent", needs_human=False, reply_to_lead=GENERAL_REPLY)
