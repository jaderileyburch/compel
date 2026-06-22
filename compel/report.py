"""Standalone HTML discovery-deficiency report."""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any

from jinja2 import Template

REPORT_TEMPLATE = """<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8">
<title>Compel :: Discovery Deficiency Report</title>
<style>
:root { color-scheme: light; --bg:#fff; --surface:#f7f7f5; --border:#d9d9d4; --text:#1a1a1a; --muted:#5c5c5c;
  --accent:#7a1f4f; --ok:#1f7a4d; --ok-bg:#e9f7f0; --flag:#b3261e; --flag-bg:#fdecec; --flag-border:#e3a9a9;
  --amber:#9a6a00; --amber-bg:#fff8e7; --amber-border:#e6d58a; }
* { box-sizing:border-box; }
body { margin:0; font-family:ui-sans-serif,system-ui,-apple-system,"Segoe UI",sans-serif; background:var(--bg); color:var(--text); line-height:1.5; }
.container { max-width:1000px; margin:0 auto; padding:40px 24px 80px; }
h1 { font-size:25px; margin:0 0 4px; font-weight:700; }
.subtitle { color:var(--muted); font-size:14px; margin:0 0 6px; }
.meta { color:var(--muted); font-size:13px; margin-bottom:8px; }
h2 { font-size:18px; margin:30px 0 10px; padding-bottom:6px; border-bottom:1px solid var(--border); }
.counts { display:flex; flex-wrap:wrap; gap:10px; margin:16px 0; }
.chip { background:var(--surface); border:1px solid var(--border); border-radius:18px; padding:5px 13px; font-size:13px; }
.chip.flag { background:var(--flag-bg); border-color:var(--flag-border); color:var(--flag); font-weight:600; }
.item { border:1px solid var(--border); border-radius:7px; padding:13px 15px; margin:11px 0; }
.item.clean { opacity:.72; }
.item.flagged { background:var(--flag-bg); border-color:var(--flag-border); }
.item .head { display:flex; justify-content:space-between; align-items:baseline; gap:12px; }
.item .label { font-weight:700; font-size:15px; }
.item .count { font-size:12px; color:var(--flag); font-weight:600; white-space:nowrap; }
.item .req { font-size:12.5px; color:var(--muted); margin-top:4px; font-style:italic; }
.def { background:var(--bg); border:1px solid var(--flag-border); border-radius:6px; padding:9px 11px; margin:8px 0; }
.def .dl { font-weight:600; font-size:13.5px; }
.def .sev { font-size:11px; text-transform:uppercase; letter-spacing:.05em; color:var(--muted); }
.def .note { font-size:13px; margin-top:3px; }
.def .matched { font-size:12px; color:var(--muted); margin-top:3px; }
.def .matched code { font-family:ui-monospace,Menlo,monospace; background:var(--surface); padding:1px 5px; border-radius:3px; }
.def .auth { font-size:12px; color:var(--accent); margin-top:3px; }
.priv { border:1px solid var(--border); border-radius:6px; padding:10px 12px; margin:8px 0; }
.priv.flagged { background:var(--flag-bg); border-color:var(--flag-border); }
.priv .e { font-size:13px; }
.priv .p { font-size:12.5px; color:var(--flag); margin-top:3px; }
.note-box { background:var(--amber-bg); border:1px solid var(--amber-border); border-radius:6px; padding:12px 14px; margin:22px 0; font-size:13px; }
.footnote { margin-top:36px; padding-top:16px; border-top:1px solid var(--border); font-size:12px; color:var(--muted); }
</style></head><body><div class="container">

<h1>Compel</h1>
<p class="subtitle">Discovery Deficiency Report :: {{ ruleset_name }}</p>
<div class="meta">Generated {{ generated_at }} :: source <code>{{ source }}</code></div>

{% set s = summary %}
<div class="counts">
  <span class="chip">{{ s.total_items }} responses</span>
  <span class="chip flag">{{ s.deficient_items }} deficient</span>
  <span class="chip">{{ s.total_deficiencies }} deficiencies</span>
  {% for cat, n in s.by_category.items() %}<span class="chip">{{ n }} {{ cat }}</span>{% endfor %}
  {% if s.privilege_entries %}<span class="chip {{ 'flag' if s.privilege_flagged else '' }}">{{ s.privilege_flagged }}/{{ s.privilege_entries }} privilege entries flagged</span>{% endif %}
</div>

<h2>Responses</h2>
{% for it in items %}
<div class="item {{ 'flagged' if it.deficiencies else 'clean' }}">
  <div class="head">
    <span class="label">{{ it.label }}</span>
    {% if it.deficiencies %}<span class="count">{{ it.deficiencies|length }} deficienc{{ 'y' if it.deficiencies|length == 1 else 'ies' }}</span>{% else %}<span class="sev">no issues flagged</span>{% endif %}
  </div>
  {% if it.request_text %}<div class="req">Request: {{ it.request_text[:240] }}{{ '...' if it.request_text|length > 240 else '' }}</div>{% endif %}
  {% for d in it.deficiencies %}
  <div class="def">
    <div class="dl">{{ d.label }}</div>
    <div class="sev">{{ d.severity }} :: {{ d.category }}</div>
    <div class="note">{{ d.note }}</div>
    {% if d.matched %}<div class="matched">Matched: {% for m in d.matched %}<code>{{ m }}</code> {% endfor %}</div>{% endif %}
    {% if d.authority %}<div class="auth">Authority (verify): {{ d.authority|join('; ') }}</div>{% endif %}
  </div>
  {% endfor %}
</div>
{% endfor %}

{% if privilege %}
<h2>Privilege log</h2>
{% for p in privilege %}
<div class="priv {{ 'flagged' if p.problems else '' }}">
  <div class="e">{{ p.entry[:260] }}{{ '...' if p.entry|length > 260 else '' }}</div>
  {% if p.problems %}<div class="p">{{ p.problems|join('; ') }}</div>{% endif %}
</div>
{% endfor %}
{% endif %}

<div class="note-box">
<strong>Not legal advice.</strong> Compel detects language patterns associated with improper objections and
evasive answers. It does not decide whether an objection is ultimately valid; that depends on the request,
the case, and the rules of your jurisdiction. The Federal Rules are the default frame and state rules differ.
A flag means a response is worth challenging or confirming, not that it is automatically improper. Verify
every item before serving a letter or filing a motion.
</div>

<div class="footnote">Generated by Compel. Designed by PinkViper Labs.</div>

</div></body></html>
"""


def generate_report(items, privilege, summary, ruleset, source: str, out_path: Path) -> None:
    html = Template(REPORT_TEMPLATE).render(
        ruleset_name=ruleset.get("name", ruleset.get("ruleset_id", "ruleset")),
        generated_at=datetime.now(timezone.utc).isoformat(),
        source=source,
        items=items,
        privilege=privilege,
        summary=summary,
    )
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html, encoding="utf-8")
