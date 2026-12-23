"""US-2: turn a raw incoming email (MIME) into an inquiry.

In production n8n reads the mailbox and POSTs the raw message to /intake/email.
"""

from email import policy
from email.parser import BytesParser
from email.utils import parseaddr

from pydantic import BaseModel

MAX_BODY = 5000


class ParsedEmail(BaseModel):
    name: str | None
    email: str
    subject: str | None
    message: str


class EmailParseError(ValueError):
    pass


def parse_email(raw: bytes) -> ParsedEmail:
    msg = BytesParser(policy=policy.default).parsebytes(raw)
    name, address = parseaddr(msg.get("From", ""))
    if "@" not in address:
        raise EmailParseError("missing sender address")

    part = msg.get_body(preferencelist=("plain", "html"))
    body = part.get_content().strip() if part is not None else ""
    if not body:
        raise EmailParseError("empty message body")

    return ParsedEmail(
        name=name or None,
        email=address,
        subject=msg.get("Subject"),
        message=body[:MAX_BODY],
    )
