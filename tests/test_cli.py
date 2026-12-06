import json

from typer.testing import CliRunner

from maskpipe.cli import app

runner = CliRunner()
LOG = "2026-12-07 INFO kyc pan=ABCPE1234F mobile=98450 12345\nplain line without data\n"


def test_scan_reports_without_raw_values(tmp_path):
    (tmp_path / "app.log").write_text(LOG, encoding="utf-8")
    report = tmp_path / "report.json"
    result = runner.invoke(app, ["scan", str(tmp_path), "--report", str(report)])
    assert result.exit_code == 0
    data = json.loads(report.read_text(encoding="utf-8"))
    assert data["totals"]["PAN"] == 1 and data["totals"]["PHONE"] == 1
    assert "ABCPE1234F" not in report.read_text(encoding="utf-8")


def test_scan_fail_on_found(tmp_path):
    (tmp_path / "app.log").write_text(LOG, encoding="utf-8")
    assert runner.invoke(app, ["scan", str(tmp_path), "--fail-on-found"]).exit_code == 1
    (tmp_path / "app.log").write_text("nothing here\n", encoding="utf-8")
    assert runner.invoke(app, ["scan", str(tmp_path), "--fail-on-found"]).exit_code == 0


def test_redact_folder_keeps_originals(tmp_path):
    src, out = tmp_path / "in", tmp_path / "out"
    (src / "sub").mkdir(parents=True)
    (src / "sub" / "app.log").write_text(LOG, encoding="utf-8")
    audit = tmp_path / "audit.db"
    result = runner.invoke(app, ["redact", str(src), "--out", str(out), "--audit", str(audit)])
    assert result.exit_code == 0, result.output
    redacted = (out / "sub" / "app.log").read_text(encoding="utf-8")
    assert "ABCPE1234F" not in redacted and "plain line without data" in redacted
    assert "ABCPE1234F" in (src / "sub" / "app.log").read_text(encoding="utf-8")
    assert audit.exists() and b"ABCPE1234F" not in audit.read_bytes()


def test_redact_refuses_to_overwrite_source(tmp_path):
    f = tmp_path / "app.log"
    f.write_text(LOG, encoding="utf-8")
    assert runner.invoke(app, ["redact", str(f), "--out", str(f), "--no-audit"]).exit_code == 2


def test_profiles_command_lists_defaults():
    result = runner.invoke(app, ["profiles"])
    assert result.exit_code == 0 and "llm_prompt" in result.output