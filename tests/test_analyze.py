"""Tests for the deficiency analyzer and the draft generators."""
from compel.analyze import (
    analyze_response, analyze_items, analyze_privilege_log, summarize, load_ruleset,
)
from compel.draft import meet_and_confer_letter, motion_to_compel

RULESET = {
    "ruleset_id": "t", "name": "Test",
    "withholding_terms": ["withheld", "withholding", "nothing is being withheld"],
    "privilege": {
        "conclusory_descriptions": ["privileged", "legal advice", "work product"],
        "required_elements": ["date", "author", "recipient", "description"],
    },
    "detectors": [
        {"id": "overbroad", "label": "Overly broad", "category": "objection", "severity": "high",
         "patterns": ["overly broad", "overbroad"], "note": "n", "fix": "state with particularity",
         "authority": ["Rule X"]},
        {"id": "subject_to", "label": "Subject to objections", "category": "evasion", "severity": "high",
         "patterns": ["subject to and without waiving"], "note": "n", "fix": "state what is withheld"},
        {"id": "will_produce", "label": "Vague promise", "category": "evasion", "severity": "medium",
         "patterns": ["will produce responsive documents"], "note": "n", "fix": "give a date"},
    ],
}


def test_detects_objection_and_evasion():
    text = "Defendant objects that this is overly broad. Subject to and without waiving, Defendant will produce responsive documents."
    found = {d["id"] for d in analyze_response(text, RULESET)}
    assert "overbroad" in found
    assert "subject_to" in found
    assert "will_produce" in found


def test_withholding_flag_added_when_objection_without_statement():
    text = "Defendant objects that this is overly broad."
    found = {d["id"] for d in analyze_response(text, RULESET)}
    assert "no_withholding_statement" in found


def test_withholding_flag_suppressed_when_stated():
    text = "Defendant objects that this is overly broad. No documents are being withheld; nothing is being withheld."
    found = {d["id"] for d in analyze_response(text, RULESET)}
    assert "no_withholding_statement" not in found


def test_no_withholding_flag_without_objection():
    text = "Admitted."
    assert analyze_response(text, RULESET) == []


def test_privilege_log_flags_conclusory_entry():
    entries = [
        "03/14/2024; email; privileged; withheld.",  # conclusory + arguably no names
        "Memo dated January 8, 2024 from A. Lawyer to B. Client analyzing detailed litigation strategy and legal advice regarding the disputed account balance and assignment history.",
    ]
    results = analyze_privilege_log(entries, RULESET)
    assert results[0]["problems"], "short conclusory entry should be flagged"
    assert not results[1]["problems"], "detailed entry should pass"


def test_summary_counts():
    items = analyze_items([
        {"type": "Interrogatory", "number": 1, "label": "Interrogatory No. 1",
         "request_text": "q", "response_text": "objects that this is overly broad"},
        {"type": "Request for Admission", "number": 1, "label": "Request for Admission No. 1",
         "request_text": "q", "response_text": "Admitted."},
    ], RULESET)
    s = summarize(items, [])
    assert s["total_items"] == 2
    assert s["deficient_items"] == 1
    assert s["by_category"]["objection"] >= 1
    assert s["by_category"]["withholding"] == 1


def test_drafts_enumerate_deficiencies():
    items = analyze_items([
        {"type": "Interrogatory", "number": 1, "label": "Interrogatory No. 1",
         "request_text": "Identify persons", "response_text": "objects overly broad. subject to and without waiving, will produce responsive documents"},
    ], RULESET)
    letter = meet_and_confer_letter(items, [])
    motion = motion_to_compel(items, [])
    assert "Interrogatory No. 1" in letter
    assert "Meet and Confer Letter" in letter
    assert "Interrogatory No. 1" in motion
    assert "Motion to Compel" in motion
    assert "Relief Requested" in motion


def test_shipped_ruleset_loads():
    rs = load_ruleset("rulesets/discovery-deficiencies.yaml")
    assert any(d["id"] == "subject_to_objections" for d in rs["detectors"])
