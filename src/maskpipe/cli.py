"""maskpipe command line: scan and redact personal data in text files, logs, CSV and JSONL."""
import fnmatch
import json
from collections import Counter
from pathlib import Path
from typing import Annotated

import typer

from maskpipe.audit.trail import AuditTrail
from maskpipe.hashing import get_salt
from maskpipe.policy.engine import get_profile, load_policy
from maskpipe.redact import TokenVault, redact_text, scan_text

app = typer.Typer(
    help="Detect and redact Indian personal data (Aadhaar, PAN, GSTIN, UPI...) in text files. "
         "This tool helps find and reduce personal-data exposure; it does not make a system compliant.",
    no_args_is_help=True,
)

TEXT_EXTS = {".txt", ".log", ".csv", ".tsv", ".jsonl", ".json", ".md", ".yaml", ".yml", ".toml",
             ".ini", ".cfg", ".conf", ".env", ".sql", ".xml", ".html", ".properties", ".sh",
             ".ps1", ".py", ".js", ".ts", ".java", ".go", ".rb", ".php"}
SKIP_DIRS = {".git", ".venv", "venv", "node_modules", "__pycache__", "build", "dist",
             ".pytest_cache", ".ruff_cache", ".mypy_cache"}

IGNORE_FILE = ".maskpipeignore"


def _excludes(cli_patterns):
    """Glob patterns from --exclude plus a .maskpipeignore file in the current folder."""
    patterns = list(cli_patterns or [])
    ignore = Path(IGNORE_FILE)
    if ignore.is_file():
        for line in ignore.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                patterns.append(line)
    return [p + "*" if p.endswith("/") else p for p in patterns]


def _is_excluded(path: Path, patterns) -> bool:
    try:
        rel = path.resolve().relative_to(Path.cwd().resolve()).as_posix()
    except ValueError:
        rel = path.as_posix()
    return any(fnmatch.fnmatch(rel, p) for p in patterns)


def _iter_files(path: Path, patterns=()):
    if path.is_file():
        yield path
        return
    for p in sorted(path.rglob("*")):
        if (p.is_file() and p.suffix.lower() in TEXT_EXTS and not SKIP_DIRS & set(p.parts)
                and not any(part.endswith(".egg-info") for part in p.parts)
                and not _is_excluded(p, patterns)):
            yield p


def _read_lines(path: Path):
    with open(path, encoding="utf-8", newline="") as f:
        yield from enumerate(f, 1)


def _load_profile(name, policy):
    try:
        return get_profile(name, policy)
    except (KeyError, ValueError, OSError) as exc:
        typer.echo(f"error: {exc}", err=True)
        raise typer.Exit(2) from exc


@app.command()
def scan(
    path: Annotated[Path, typer.Argument(exists=True, help="File or folder to scan.")],
    profile: Annotated[str, typer.Option(help="Policy profile to use.")] = "logs",
    policy: Annotated[Path | None, typer.Option(help="Custom policy YAML.")] = None,
    report: Annotated[Path | None, typer.Option(help="Write a JSON report (no raw values).")] = None,
    fail_on_found: Annotated[bool, typer.Option("--fail-on-found", help="Exit 1 if anything is found.")] = False,
    exclude: Annotated[list[str] | None, typer.Option(help="Glob to skip, e.g. 'tests/*'. Repeatable.")] = None,
):
    """Find personal data without changing any file."""
    prof = _load_profile(profile, policy)
    patterns = _excludes(exclude)
    totals, files_report, scanned = Counter(), [], 0
    for f in _iter_files(path, patterns):
        found = []
        try:
            for n, line in _read_lines(f):
                for d in scan_text(line, prof):
                    found.append({"type": d.type, "line": n, "start": d.start, "end": d.end,
                                  "confidence": round(d.confidence, 2)})
        except UnicodeDecodeError:
            typer.echo(f"skipped (not UTF-8 text): {f}", err=True)
            continue
        scanned += 1
        totals.update(x["type"] for x in found)
        if found:
            files_report.append({"path": str(f), "detections": found})
    typer.echo(f"Scanned {scanned} file(s); {len(files_report)} contain personal data (profile '{profile}').")
    for etype, n in sorted(totals.items()):
        typer.echo(f"  {etype:<8} {n}")
    if report:
        payload = {"profile": profile, "files_scanned": scanned, "totals": dict(totals), "files": files_report}
        report.write_text(json.dumps(payload, indent=2), encoding="utf-8")
        typer.echo(f"Report written to {report} (positions and types only, no raw values).")
    if fail_on_found and files_report:
        raise typer.Exit(1)


@app.command()
def check(
    files: Annotated[list[Path], typer.Argument(help="Files to check (pre-commit passes the staged ones).")],
    profile: Annotated[str, typer.Option(help="Policy profile to use.")] = "logs",
    policy: Annotated[Path | None, typer.Option(help="Custom policy YAML.")] = None,
    exclude: Annotated[list[str] | None, typer.Option(help="Glob to skip, e.g. 'tests/*'. Repeatable.")] = None,
):
    """Exit 1 if any file contains personal data. Prints file:line and type, never the value."""
    prof = _load_profile(profile, policy)
    patterns = _excludes(exclude)
    hits, bad_files = 0, set()
    for f in files:
        if not f.is_file() or _is_excluded(f, patterns):
            continue
        try:
            for n, line in _read_lines(f):
                for d in scan_text(line, prof):
                    typer.echo(f"{f}:{n}: {d.type} (confidence {d.confidence:.2f})")
                    hits += 1
                    bad_files.add(f)
        except UnicodeDecodeError:
            continue
    if hits:
        typer.echo(f"maskpipe: {hits} possible personal-data hit(s) in {len(bad_files)} file(s). "
                   f"Remove them, or exclude test fixtures with --exclude or {IGNORE_FILE}.", err=True)
        raise typer.Exit(1)


def _dest_for(src: Path, root: Path, out: Path) -> Path:
    if root.is_file():
        return out / src.name if out.is_dir() else out
    return out / src.relative_to(root)


@app.command()
def redact(
    path: Annotated[Path, typer.Argument(exists=True, help="File or folder to redact.")],
    out: Annotated[Path, typer.Option("--out", "-o", help="Output file or folder (originals are never modified).")],
    profile: Annotated[str, typer.Option(help="Policy profile to use.")] = "logs",
    policy: Annotated[Path | None, typer.Option(help="Custom policy YAML.")] = None,
    audit: Annotated[Path, typer.Option(help="SQLite audit trail (hashes only, never raw values).")] = Path("maskpipe_audit.db"),
    no_audit: Annotated[bool, typer.Option("--no-audit", help="Do not write an audit trail.")] = False,
    fail_on_block: Annotated[bool, typer.Option("--fail-on-block", help="Exit 1 if a 'block' rule fired.")] = False,
):
    """Write redacted copies of the files and record what was done in the audit trail."""
    prof = _load_profile(profile, policy)
    salt = get_salt()
    trail = None if no_audit else AuditTrail(audit)
    totals, files_done, blocked_lines = Counter(), 0, 0
    try:
        for src in _iter_files(path):
            dest = _dest_for(src, path, out)
            if dest.resolve() == src.resolve():
                typer.echo(f"error: output would overwrite {src}", err=True)
                raise typer.Exit(2)
            dest.parent.mkdir(parents=True, exist_ok=True)
            vault, pieces = TokenVault(), []
            try:
                for n, line in _read_lines(src):
                    res = redact_text(line, prof, salt, vault=vault, audit=trail, source=src, line_no=n)
                    pieces.append(res.text)
                    totals.update(d.type for d in res.detections)
                    blocked_lines += res.blocked
            except UnicodeDecodeError:
                typer.echo(f"skipped (not UTF-8 text): {src}", err=True)
                continue
            with open(dest, "w", encoding="utf-8", newline="") as f:
                f.write("".join(pieces))
            files_done += 1
    finally:
        if trail:
            trail.close()
    typer.echo(f"Redacted {files_done} file(s) into {out} (profile '{profile}').")
    for etype, n in sorted(totals.items()):
        typer.echo(f"  {etype:<8} {n}")
    if trail:
        typer.echo(f"Audit trail: {audit}")
    if fail_on_block and blocked_lines:
        typer.echo(f"{blocked_lines} line(s) triggered a 'block' rule.", err=True)
        raise typer.Exit(1)


@app.command()
def profiles(policy: Annotated[Path | None, typer.Option(help="Custom policy YAML.")] = None):
    """List the profiles in the policy file."""
    for name, p in load_policy(policy).items():
        typer.echo(f"{name}: min_confidence={p.min_confidence} spacy={p.use_spacy} "
                   f"default={p.default_action} overrides={p.actions or '-'}")


if __name__ == "__main__":
    app()