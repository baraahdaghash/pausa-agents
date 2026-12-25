"""US-4 and the human-escalation rule of US-3."""

import pytest

from app.models import Category, Classification
from app.router import CAREFUL_REPLY, route


def c(cat, conf=0.95):
    return Classification(category=cat, confidence=conf)


def test_maintenance_goes_to_maintenance_owner(settings):
    d = route(c(Category.MAINTENANCE), settings)
    assert d.queue == "maintenance"
    assert d.notify == "maint@pausa.test"


def test_quote_goes_to_quote_agent(settings):
    d = route(c(Category.QUOTE), settings)
    assert d.queue == "quote_agent" and not d.needs_human


def test_general_goes_to_general_agent(settings):
    assert route(c(Category.GENERAL), settings).queue == "general_agent"


def test_urgent_always_goes_to_human(settings):
    d = route(c(Category.URGENT, 0.99), settings)
    assert d.queue == "human" and d.needs_human


@pytest.mark.parametrize("cat", list(Category))
def test_low_confidence_goes_to_human_with_careful_reply(settings, cat):
    d = route(c(cat, 0.5), settings)
    assert d.queue == "human"
    assert d.reply_to_lead == CAREFUL_REPLY


def test_threshold_is_inclusive(settings):
    assert route(c(Category.QUOTE, 0.7), settings).queue == "quote_agent"
