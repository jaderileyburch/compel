"""Parse a discovery responses document into auditable pieces.

Turns a served set of responses into a list of items, one per numbered request,
each split into the request text and the response text. Also pulls a privilege
log section if one is present.

Discovery responses are not perfectly standardized. The parser handles the
common headings (Interrogatory, Request for Production, Request for Admission,
and their abbreviations) with or without "No."; documents that stray far from
these will parse less cleanly, which is a limitation to keep in mind.
"""
from __future__ import annotations

import re
from typing import Any

_TYPE_ALIASES = {
    "INTERROGATORY": "Interrogatory",
    "INTERROGATORIES": "Interrogatory",
    "REQUEST FOR PRODUCTION": "Request for Production",
    "REQUESTS FOR PRODUCTION": "Request for Production",
    "RFP": "Request for Production",
    "REQUEST FOR ADMISSION": "Request for Admission",
    "REQUESTS FOR ADMISSION": "Request for Admission",
    "RFA": "Request for Admission",
    "REQUEST": "Request",
}

_HEADER_RE = re.compile(
    r"(?im)^\s*(?P<type>INTERROGATORIES|INTERROGATORY|REQUESTS FOR PRODUCTION|REQUEST FOR PRODUCTION|"
    r"REQUESTS FOR ADMISSION|REQUEST FOR ADMISSION|RFP|RFA|REQUEST)\s*(?:NO\.?|NUMBER|#)?\s*(?P<num>\d+)\s*[:.)]?",
)

_RESPONSE_RE = re.compile(r"(?im)^\s*(?:RESPONSE|ANSWER|OBJECTION)\b(?:\s+TO[^\n:]*)?\s*[:.]?")

_PRIV_HEADER_RE = re.compile(r"(?im)^\s*(?:PRIVILEGE\s+LOG|LOG\s+OF\s+WITHHELD\s+DOCUMENTS)\b.*$")


def _normalize_type(raw: str) -> str:
    return _TYPE_ALIASES.get(raw.upper().strip(), raw.title())


def split_privilege_log(text: str) -> tuple[str, list[str]]:
    """Return (body_without_log, privilege_log_entries)."""
    m = _PRIV_HEADER_RE.search(text)
    if not m:
        return text, []
    body = text[:m.start()]
    log_block = text[m.end():]
    entries = [ln.strip() for ln in re.split(r"\n\s*\n|\n(?=\d+[.)\s])", log_block) if ln.strip()]
    # Drop a header/legend line if it looks like column titles.
    entries = [e for e in entries if not re.match(r"(?i)^(no\.?|date|author|recipient|description)\b", e) or len(e) > 60]
    return body, entries


def parse_items(text: str) -> list[dict[str, Any]]:
    """Split the document into items: one per numbered request/response."""
    body, _ = split_privilege_log(text)
    matches = list(_HEADER_RE.finditer(body))
    items: list[dict[str, Any]] = []
    for i, m in enumerate(matches):
        start = m.end()
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        block = body[start:end].strip()

        rtype = _normalize_type(m.group("type"))
        number = int(m.group("num"))

        resp_m = _RESPONSE_RE.search(block)
        if resp_m:
            request_text = block[:resp_m.start()].strip()
            response_text = block[resp_m.end():].strip()
        else:
            request_text = ""
            response_text = block

        items.append({
            "type": rtype,
            "number": number,
            "label": f"{rtype} No. {number}",
            "request_text": request_text,
            "response_text": response_text,
        })
    return items


def parse(text: str) -> dict[str, Any]:
    """Full parse: items plus privilege log entries."""
    _, priv_entries = split_privilege_log(text)
    return {"items": parse_items(text), "privilege_log": priv_entries}
