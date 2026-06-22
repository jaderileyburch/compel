"""Apply the deficiency detectors to parsed discovery responses.

For each response: run every detector, then add a withholding-statement flag if
the response raises an objection but never says whether anything is withheld.
For each privilege-log entry: check for the required elements and conclusory
descriptions. Detection is by language pattern; a flag means "this needs to be
addressed or justified," not a final legal conclusion.
"""
from __future__ import annotations

import re
from pathlib import Path
from typing import Any

import yaml

SEVERITY_RANK = {"high": 0, "medium": 1, "low": 2}
_DATE_RE = re.compile(
    r"\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{2}-\d{2}|"
    r"(?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{1,2},?\s+\d{4})\b",
    re.I,
)


def load_ruleset(path: str | Path) -> dict[str, Any]:
    p = Path(path)
    if not p.exists():
        raise FileNotFoundError(f"Ruleset not found: {p}")
    data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    if not data.get("detectors"):
        raise ValueError(f"Ruleset '{p}' defines no detectors.")
    return data


def _present(patterns: list[str], text_lower: str) -> list[str]:
    return [p for p in (patterns or []) if p.lower() in text_lower]


def _regex_hits(patterns: list[str], text: str) -> list[str]:
    hits = []
    for rx in patterns or []:
        if re.search(rx, text, re.I):
            hits.append(rx)
    return hits


def analyze_response(response_text: str, ruleset: dict[str, Any]) -> list[dict[str, Any]]:
    text = response_text or ""
    low = text.lower()
    found: list[dict[str, Any]] = []

    for det in ruleset["detectors"]:
        matched = _present(det.get("patterns", []), low) + _regex_hits(det.get("regex", []), text)
        if matched:
            found.append({
                "id": det.get("id"),
                "label": det.get("label", det.get("id")),
                "category": det.get("category", "objection"),
                "severity": str(det.get("severity", "medium")).lower(),
                "matched": matched,
                "note": det.get("note", ""),
                "fix": det.get("fix", ""),
                "authority": list(det.get("authority") or []),
            })

    # Withholding-statement check: objection raised but silence on withholding.
    has_objection = any(d["category"] == "objection" for d in found)
    withholding_terms = ruleset.get("withholding_terms") or []
    if has_objection and not _present(withholding_terms, low):
        found.append({
            "id": "no_withholding_statement",
            "label": "No statement whether anything is being withheld",
            "category": "withholding",
            "severity": "high",
            "matched": [],
            "note": "An objection was raised but the response does not state whether any responsive "
                    "information or documents are being withheld on the basis of that objection.",
            "fix": "state plainly whether anything is being withheld on the basis of each objection",
            "authority": ["Fed. R. Civ. P. 34(b)(2)(C)"],
        })

    found.sort(key=lambda d: SEVERITY_RANK.get(d["severity"], 1))
    return found


def analyze_items(items: list[dict[str, Any]], ruleset: dict[str, Any]) -> list[dict[str, Any]]:
    results = []
    for item in items:
        deficiencies = analyze_response(item["response_text"], ruleset)
        results.append({**item, "deficiencies": deficiencies})
    return results


def analyze_privilege_log(entries: list[str], ruleset: dict[str, Any]) -> list[dict[str, Any]]:
    priv = ruleset.get("privilege") or {}
    conclusory = priv.get("conclusory_descriptions") or []
    results = []
    for entry in entries:
        low = entry.lower()
        problems: list[str] = []
        if not _DATE_RE.search(entry):
            problems.append("no date")
        # Names: look for an author/recipient signal or capitalized name tokens.
        if not re.search(r"(?i)\b(from|to|author|recipient|by)\b", entry) and \
           not re.search(r"\b[A-Z][a-z]+\s+[A-Z][a-z]+\b", entry):
            problems.append("no identifiable author or recipient")
        # Conclusory description with little else.
        hit = [c for c in conclusory if c.lower() in low]
        words = len(re.findall(r"\w+", entry))
        if hit and words < 18:
            problems.append(f"conclusory description ({hit[0]}) without facts supporting the privilege")
        results.append({"entry": entry, "problems": problems})
    return results


def summarize(items: list[dict[str, Any]], priv_results: list[dict[str, Any]]) -> dict[str, Any]:
    deficient_items = [it for it in items if it["deficiencies"]]
    total_def = sum(len(it["deficiencies"]) for it in items)
    by_category: dict[str, int] = {}
    for it in items:
        for d in it["deficiencies"]:
            by_category[d["category"]] = by_category.get(d["category"], 0) + 1
    priv_flagged = [p for p in priv_results if p["problems"]]
    return {
        "total_items": len(items),
        "deficient_items": len(deficient_items),
        "total_deficiencies": total_def,
        "by_category": by_category,
        "privilege_entries": len(priv_results),
        "privilege_flagged": len(priv_flagged),
    }
