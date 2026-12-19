from typer.testing import CliRunner

from maskpipe.cli import app

runner = CliRunner()


def _write(tmp_path, name, text):
    f = tmp_path / name
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text(text, encoding="utf-8")
    return f


def test_check_fails_and_never_prints_values(tmp_path):
    f = _write(tmp_path, "config.env", "OWNER_PAN=ABCPE1234F\n")
    result = runner.invoke(app, ["check", str(f)])
    assert result.exit_code == 1
    assert "config.env:1: PAN" in result.output and "ABCPE1234F" not in result.output


def test_check_passes_clean_files(tmp_path):
    f = _write(tmp_path, "ok.txt", "nothing personal here\n")
    assert runner.invoke(app, ["check", str(f)]).exit_code == 0


def test_check_exclude_option(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    f = _write(tmp_path, "tests/fixture.txt", "pan ABCPE1234F\n")
    assert runner.invoke(app, ["check", "tests/fixture.txt"]).exit_code == 1
    assert runner.invoke(app, ["check", "tests/fixture.txt", "--exclude", "tests/*"]).exit_code == 0
    assert f.exists()


def test_maskpipeignore_file(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    _write(tmp_path, "data/sample.txt", "pan ABCPE1234F\n")
    (tmp_path / ".maskpipeignore").write_text("# fixtures\ndata/\n", encoding="utf-8")
    assert runner.invoke(app, ["check", "data/sample.txt"]).exit_code == 0
    assert runner.invoke(app, ["scan", ".", "--fail-on-found"]).exit_code == 0


def test_missing_files_are_ignored(tmp_path):
    assert runner.invoke(app, ["check", str(tmp_path / "deleted.txt")]).exit_code == 0