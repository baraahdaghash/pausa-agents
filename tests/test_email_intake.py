"""US-2 unit tests for parsing incoming emails."""

import pytest

from app.email_intake import EmailParseError, parse_email


def raw(body="אשמח להצעת מחיר", sender="Dana <dana@example.com>", subject="הצעת מחיר"):
    return (
        f"From: {sender}\nTo: info@pausa.test\nSubject: {subject}\n"
        "Content-Type: text/plain; charset=utf-8\n\n" + body
    ).encode("utf-8")


def test_parses_sender_subject_and_body():
    p = parse_email(raw())
    assert p.email == "dana@example.com"
    assert p.name == "Dana"
    assert p.subject == "הצעת מחיר"
    assert p.message == "אשמח להצעת מחיר"


def test_missing_sender_is_rejected():
    with pytest.raises(EmailParseError):
        parse_email(raw(sender=""))


def test_empty_body_is_rejected():
    with pytest.raises(EmailParseError):
        parse_email(raw(body="   "))


def test_long_body_is_cut():
    assert len(parse_email(raw(body="א" * 9000)).message) == 5000
