"""Tests for the discovery response parser."""
from compel.parse import parse, parse_items, split_privilege_log

DOC = """INTERROGATORY NO. 1: Identify all persons.

RESPONSE: Defendant objects that this is vague and overly broad.

REQUEST FOR PRODUCTION NO. 3: Produce the agreement.

RESPONSE: Defendant will produce responsive documents.

RFA NO. 2: Admit the debt.

RESPONSE: Denied.

PRIVILEGE LOG

1. 03/14/2024; email; privileged communication; withheld.
"""


def test_parses_each_item():
    items = parse_items(DOC)
    assert len(items) == 3
    assert items[0]["type"] == "Interrogatory" and items[0]["number"] == 1
    assert items[1]["type"] == "Request for Production" and items[1]["number"] == 3
    assert items[2]["type"] == "Request for Admission" and items[2]["number"] == 2


def test_splits_request_and_response():
    items = parse_items(DOC)
    assert "Identify all persons" in items[0]["request_text"]
    assert "vague and overly broad" in items[0]["response_text"]
    assert "RESPONSE" not in items[0]["response_text"]


def test_privilege_log_extracted():
    body, entries = split_privilege_log(DOC)
    assert "PRIVILEGE LOG" not in body
    assert len(entries) == 1
    assert "privileged communication" in entries[0]


def test_parse_combines():
    parsed = parse(DOC)
    assert len(parsed["items"]) == 3
    assert len(parsed["privilege_log"]) == 1


def test_response_only_block():
    doc = "INTERROGATORY NO. 5: A question with no response marker block of text."
    items = parse_items(doc)
    assert len(items) == 1
    # No RESPONSE marker: whole block becomes the response text.
    assert items[0]["number"] == 5
