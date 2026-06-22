# Compel

**Discovery Deficiency Engine**

_Designed by PinkViper Labs._

![Discovery deficiency report](assets/screenshot-report.png)

Compel ingests a served set of discovery responses, parses them into individual request-and-response items, and flags the deficiencies in each one: improper boilerplate objections, evasive non-answers, answers given "subject to" objections that never say what was withheld, and inadequate privilege-log entries. Then it drafts the meet-and-confer letter and the motion-to-compel skeleton with every deficiency enumerated by request number.

Counsel who are used to burying a pro se litigant under stonewalling objections do not expect a clean, itemized motion to compel the same afternoon. Compel turns a pile of objections into that motion. It runs on your machine on a single document. No account, no network, no database.

## Not legal advice

Compel detects language patterns associated with improper objections and evasive answers. It does not decide whether an objection is ultimately valid; that depends on the request, the case, and the rules of your jurisdiction. The Federal Rules are the default frame here and state discovery rules differ. A flag means a response is worth challenging or confirming, not that it is automatically improper. Verify every item before you serve a letter or file a motion. The letter and motion are skeletons with placeholders, not finished filings.

## Install

```
git clone https://github.com/jaderileyburch/compel.git
cd compel
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

Requires Python 3.10 or newer. Plain text and Markdown work out of the box. To read PDF or Word responses directly, also install one of `pdfplumber` or `pypdf` (PDF) and `python-docx` (.docx), or export the responses to a `.txt` file first.

## Quick start

```
python cli.py rulesets
python cli.py audit examples/sample-responses.txt
python cli.py report examples/sample-responses.txt
python cli.py letter examples/sample-responses.txt
python cli.py motion examples/sample-responses.txt
```

`audit` prints the deficiency summary. `report` writes an HTML report. `letter` drafts the meet-and-confer letter. `motion` drafts the motion-to-compel skeleton. Outputs land in `out/` by default.

## Commands

| Command | What it does |
|---|---|
| `rulesets` | List available rulesets |
| `audit <responses>` | Parse and audit; print the deficiency summary |
| `report <responses>` | Write an HTML deficiency report |
| `letter <responses>` | Draft the meet-and-confer letter |
| `motion <responses>` | Draft the motion-to-compel skeleton |

Each accepts `--ruleset <name-or-path>` (default `discovery-deficiencies`); file commands accept `--out`.

## What it parses and what it flags

The parser splits a responses document into items by their headings (Interrogatory, Request for Production, Request for Admission, and the common abbreviations, with or without "No."), separating each request from its response, and pulls a privilege log section if one is present. Discovery responses are not perfectly standardized, so unusual formats parse less cleanly.

For each response, the detectors flag the familiar moves: vague-and-ambiguous, overly broad, and unduly burdensome objections asserted without particularity; the outdated "reasonably calculated to lead to admissible evidence" relevance formulation that the 2015 amendments removed from the federal standard; relevance and privilege boilerplate; answers given "subject to and without waiving" objections; vague promises to produce; non-specific document references in lieu of an answer; "lacks sufficient information" without a reasonable inquiry; and "discovery is ongoing" non-answers. On top of those, if a response raises any objection but never states whether anything is being withheld, Compel flags that separately, since that statement is required.

For privilege-log entries, it checks for a date, an identifiable author or recipient, and whether the description is conclusory ("legal advice," "privileged") without facts that would let anyone assess the claim.

## Rulesets

The shipped `discovery-deficiencies.yaml` is the default detector set, framed on the Federal Rules. Discovery rules vary by jurisdiction, so copy `rulesets/_template.yaml` and adjust the patterns, notes, and authorities to your forum. Each detector carries an `authority` field that flows into the report and the motion; the shipped entries are mostly placeholders for you to replace with verified citations.

## Development

```
pip install -r requirements-dev.txt
pytest
```

Tests cover the parser, the deficiency analyzer, the withholding logic, the privilege-log checks, and the draft generators. None touch the network.

## License

Released under the MIT License. See `LICENSE`.

## Disclaimer

Compel is a self-help screening tool for reviewing discovery responses served on you. It is not legal advice and does not create an attorney-client relationship. Verify everything against the law of your jurisdiction.
