"""Command line interface for Compel.

Parse served discovery responses, flag deficiencies, and draft the meet-and-confer
letter and the motion to compel. Not legal advice. Designed by PinkViper Labs.
"""
from __future__ import annotations

from pathlib import Path

import click
import yaml

from compel import analyze as analyze_mod
from compel import draft as draft_mod
from compel import extract as extract_mod
from compel import parse as parse_mod
from compel import report as report_mod

DEFAULT_RULESETS_DIR = "rulesets"
DEFAULT_RULESET = "discovery-deficiencies"
DEFAULT_OUT_DIR = "out"


def _ruleset_path(ruleset: str, rulesets_dir: str) -> Path:
    p = Path(ruleset)
    return p if p.exists() else Path(rulesets_dir) / f"{ruleset}.yaml"


@click.group()
@click.option("--rulesets-dir", default=DEFAULT_RULESETS_DIR, show_default=True)
@click.pass_context
def cli(ctx, rulesets_dir):
    """Compel: discovery deficiency engine. Not legal advice. Designed by PinkViper Labs."""
    ctx.ensure_object(dict)
    ctx.obj["rulesets_dir"] = rulesets_dir


def _run(ctx, responses, ruleset):
    rpath = _ruleset_path(ruleset, ctx.obj["rulesets_dir"])
    rs = analyze_mod.load_ruleset(rpath)
    text = extract_mod.extract_text(responses)
    parsed = parse_mod.parse(text)
    items = analyze_mod.analyze_items(parsed["items"], rs)
    priv = analyze_mod.analyze_privilege_log(parsed["privilege_log"], rs)
    summary = analyze_mod.summarize(items, priv)
    return rs, items, priv, summary


@cli.command()
@click.pass_context
def rulesets(ctx):
    """List available rulesets."""
    d = Path(ctx.obj["rulesets_dir"])
    files = sorted(p for p in d.glob("*.yaml") if not p.stem.startswith("_")) if d.exists() else []
    if not files:
        click.echo("No rulesets found.")
        return
    for path in files:
        cfg = yaml.safe_load(path.read_text()) or {}
        click.echo(f"  {path.stem:<26} {cfg.get('name', '(unnamed)')} ({len(cfg.get('detectors', []))} detectors)")


@cli.command()
@click.argument("responses", type=click.Path(exists=True))
@click.option("--ruleset", default=DEFAULT_RULESET, show_default=True)
@click.pass_context
def audit(ctx, responses, ruleset):
    """Parse and audit discovery responses; print the deficiency summary."""
    try:
        rs, items, priv, summary = _run(ctx, responses, ruleset)
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e))

    click.echo(f"\nCompel audit :: {rs.get('name', ruleset)}")
    click.echo(f"Source: {responses}\n")
    click.echo(f"{summary['total_items']} responses parsed :: {summary['deficient_items']} deficient :: "
               f"{summary['total_deficiencies']} deficiencies")
    if summary["privilege_entries"]:
        click.echo(f"Privilege log: {summary['privilege_flagged']} of {summary['privilege_entries']} entries flagged")
    click.echo("")
    for it in items:
        if not it["deficiencies"]:
            continue
        click.echo(f"{it['label']}:")
        for d in it["deficiencies"]:
            click.echo(f"  [{d['severity']}] {d['label']}")
    click.echo("\nNot legal advice. Verify each flag against the request and your jurisdiction's rules.")


@cli.command()
@click.argument("responses", type=click.Path(exists=True))
@click.option("--ruleset", default=DEFAULT_RULESET, show_default=True)
@click.option("--out", default=None, help="Output HTML path (default: out/deficiency-report.html).")
@click.pass_context
def report(ctx, responses, ruleset, out):
    """Write an HTML deficiency report."""
    try:
        rs, items, priv, summary = _run(ctx, responses, ruleset)
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e))
    out_path = Path(out) if out else Path(DEFAULT_OUT_DIR) / "deficiency-report.html"
    report_mod.generate_report(items, priv, summary, rs, str(responses), out_path)
    click.echo(f"Wrote: {out_path}")


@cli.command()
@click.argument("responses", type=click.Path(exists=True))
@click.option("--ruleset", default=DEFAULT_RULESET, show_default=True)
@click.option("--out", default=None, help="Output Markdown path (default: out/meet-and-confer.md).")
@click.pass_context
def letter(ctx, responses, ruleset, out):
    """Draft the meet-and-confer letter."""
    try:
        rs, items, priv, summary = _run(ctx, responses, ruleset)
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e))
    md = draft_mod.meet_and_confer_letter(items, priv)
    out_path = Path(out) if out else Path(DEFAULT_OUT_DIR) / "meet-and-confer.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    click.echo(f"Wrote: {out_path}  ({summary['deficient_items']} deficient responses)")


@cli.command()
@click.argument("responses", type=click.Path(exists=True))
@click.option("--ruleset", default=DEFAULT_RULESET, show_default=True)
@click.option("--out", default=None, help="Output Markdown path (default: out/motion-to-compel.md).")
@click.pass_context
def motion(ctx, responses, ruleset, out):
    """Draft the motion-to-compel skeleton."""
    try:
        rs, items, priv, summary = _run(ctx, responses, ruleset)
    except (FileNotFoundError, ValueError, RuntimeError) as e:
        raise click.ClickException(str(e))
    md = draft_mod.motion_to_compel(items, priv)
    out_path = Path(out) if out else Path(DEFAULT_OUT_DIR) / "motion-to-compel.md"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(md, encoding="utf-8")
    click.echo(f"Wrote: {out_path}  ({summary['deficient_items']} deficient responses)")


if __name__ == "__main__":
    cli(obj={})
