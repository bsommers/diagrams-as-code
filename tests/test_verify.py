"""Exercise reporting without recursively running the whole suite."""
import json
from pathlib import Path
import runpy
import subprocess
import sys

SCRIPT = Path(__file__).resolve().parents[1] / "tools" / "verify.py"


def test_verify_json_handles_errors_and_continues(monkeypatch, capsys):
    verify = runpy.run_path(str(SCRIPT))
    calls = []

    def run(command, *, cwd, stdout, stderr):
        assert cwd == SCRIPT.parents[1]
        calls.append(command)
        if command == verify["CHECKS"]["tests"]:
            stdout.write(b"x" * 6000 + b"failed test")
            return subprocess.CompletedProcess(command, 1)
        if command[0] == "git":
            raise FileNotFoundError("git missing")
        return subprocess.CompletedProcess(command, 0)

    monkeypatch.setattr(subprocess, "run", run)
    assert verify["main"](["--only", "diff", "tests", "docs", "docs", "--json"]) == 1
    report = json.loads(capsys.readouterr().out)
    assert report["schema_version"] == 1 and report["passed"] is False
    tests, docs, diff = report["checks"]
    assert tests["truncated"] and tests["tail"].endswith("failed test")
    assert len(tests["tail"]) == 4096
    assert [r["exit_code"] for r in (tests, docs, diff)] == [1, 0, 127]
    assert calls == [verify["CHECKS"][key] for key in ("tests", "docs", "diff")]


def test_verify_cli_from_outside_repo(tmp_path):
    cmd = [sys.executable, str(SCRIPT), "--only", "site"]
    result = subprocess.run(cmd + ["--json"], cwd=tmp_path, capture_output=True, text=True, check=True)
    report = json.loads(result.stdout)
    assert report["passed"] and report["checks"][0]["name"] == "site"
    assert "Running site" in result.stderr
    assert "PASS site" in subprocess.check_output(cmd, cwd=tmp_path, text=True)
    assert subprocess.run(cmd + ["unknown"], cwd=tmp_path).returncode == 2
