"""Test suite for BLOON_MACHINE CLI v0.2 — HANKER Terminal Layer."""
import subprocess
import sys
import json
import os
import shutil
import tempfile
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parent.parent


def run_cli(*args, stdin_data=None, cwd=None):
    """Run the CLI as a subprocess and return (returncode, stdout, stderr).

    Output is decoded as UTF-8 to match the CLI's forced UTF-8 stdout.
    """
    cmd = [sys.executable, str(REPO_ROOT / "cli.py")] + list(args)
    result = subprocess.run(
        cmd,
        input=stdin_data,
        capture_output=True,
        text=True,
        encoding="utf-8",
        cwd=str(cwd) if cwd else str(REPO_ROOT),
    )
    return result.returncode, result.stdout, result.stderr


# ---------------------------------------------------------------------------
# CLI help
# ---------------------------------------------------------------------------

class TestCLIHelp:
    def test_help_flag(self):
        rc, stdout, stderr = run_cli("--help")
        assert rc == 0
        assert "BLOON_MACHINE" in stdout
        assert "decide" in stdout
        assert "status" in stdout
        assert "verify" in stdout
        assert "version" in stdout

    def test_no_args_shows_usage(self):
        rc, stdout, stderr = run_cli()
        assert rc == 1
        assert "BLOON_MACHINE" in stdout


# ---------------------------------------------------------------------------
# CLI version
# ---------------------------------------------------------------------------

class TestCLIVersion:
    def test_version_output(self):
        rc, stdout, stderr = run_cli("version")
        assert rc == 0
        assert "BLOON_MACHINE v0.2" in stdout

    def test_version_json(self):
        rc, stdout, stderr = run_cli("version", "--json")
        assert rc == 0
        data = json.loads(stdout.strip())
        assert data["version"] == "0.2"


# ---------------------------------------------------------------------------
# CLI status
# ---------------------------------------------------------------------------

class TestCLIStatus:
    def test_status_output(self):
        rc, stdout, stderr = run_cli("status")
        assert rc == 0
        assert "BLOON_MACHINE STATUS" in stdout
        assert "Engine:" in stdout
        assert "READY" in stdout

    def test_status_json(self):
        rc, stdout, stderr = run_cli("status", "--json")
        assert rc == 0
        data = json.loads(stdout.strip())
        assert "engine" in data
        assert "rules" in data
        assert "state" in data
        assert "system" in data
        assert data["system"] == "OPERATIONAL"


# ---------------------------------------------------------------------------
# CLI verify
# ---------------------------------------------------------------------------

class TestCLIVerify:
    def test_verify_passes(self):
        rc, stdout, stderr = run_cli("verify")
        assert rc == 0
        assert "BLOON_MACHINE VERIFY" in stdout
        assert "System Integrity: PASS" in stdout

    def test_verify_json(self):
        rc, stdout, stderr = run_cli("verify", "--json")
        assert rc == 0
        data = json.loads(stdout.strip())
        assert data["system_integrity"] == "PASS"
        assert isinstance(data["checks"], list)

    def test_verify_checks_logic(self):
        """Verify that the verify logic correctly detects all checks."""
        sys.path.insert(0, str(REPO_ROOT))
        from cli import _run_verify_checks
        checks = _run_verify_checks()
        assert all(passed for _, passed in checks)

    def test_verify_failure_returns_nonzero(self):
        """Regression: broken installation must make verify exit non-zero."""
        with tempfile.TemporaryDirectory() as tmpdir:
            tmp = Path(tmpdir)
            shutil.copy(str(REPO_ROOT / "cli.py"), str(tmp / "cli.py"))
            shutil.copytree(
                str(REPO_ROOT / "engine"),
                str(tmp / "engine"),
                ignore=shutil.ignore_patterns("__pycache__"),
            )
            # state/ and rules/ intentionally NOT copied
            cmd = [sys.executable, str(tmp / "cli.py"), "verify"]
            result = subprocess.run(
                cmd, capture_output=True, text=True, encoding="utf-8"
            )
            assert result.returncode != 0
            assert "System Integrity: FAIL" in result.stdout


# ---------------------------------------------------------------------------
# CLI inspect
# ---------------------------------------------------------------------------

class TestCLIInspect:
    def test_inspect_output(self):
        rc, stdout, stderr = run_cli("inspect")
        assert rc == 0
        assert "BLOON_MACHINE" in stdout
        assert "Engine" in stdout
        assert "rule_engine" in stdout
        assert "validator" in stdout

    def test_inspect_json(self):
        rc, stdout, stderr = run_cli("inspect", "--json")
        assert rc == 0
        data = json.loads(stdout.strip())
        assert "engine" in data
        assert "rule_engine" in data["engine"]


# ---------------------------------------------------------------------------
# CLI unknown command / invalid argument
# ---------------------------------------------------------------------------

class TestCLIErrors:
    def test_unknown_command(self):
        rc, stdout, stderr = run_cli("quantum_bullshit")
        assert rc == 1
        assert "Unknown command" in stdout

    def test_decide_missing_task(self):
        rc, stdout, stderr = run_cli("decide")
        assert rc == 1
        assert "Usage" in stdout


# ---------------------------------------------------------------------------
# CLI decide backward compatibility
# ---------------------------------------------------------------------------

class TestCLIDecideBackwardCompat:
    def test_decide_accept(self):
        rc, stdout, stderr = run_cli("decide", "examples/task.json", stdin_data="yes\n")
        assert rc == 0
        assert "Decision: ACCEPT" in stdout

    def test_decide_json(self):
        rc, stdout, stderr = run_cli("decide", "examples/task.json", "--json", stdin_data="yes\n")
        assert rc == 0
        data = json.loads(stdout.strip())
        assert data["decision"] == "ACCEPT"
        assert data["result"] == "VALID"

    def test_decide_abort(self):
        rc, stdout, stderr = run_cli("decide", "examples/task.json", stdin_data="no\n")
        assert rc == 0
        assert "ABORTED" in stdout


# ---------------------------------------------------------------------------
# CLI JSON purity
# ---------------------------------------------------------------------------

class TestCLIJSONPurity:
    def test_status_json_is_pure(self):
        rc, stdout, stderr = run_cli("status", "--json")
        assert rc == 0
        data = json.loads(stdout.strip())
        assert isinstance(data, dict)

    def test_verify_json_is_pure(self):
        rc, stdout, stderr = run_cli("verify", "--json")
        assert rc == 0
        data = json.loads(stdout.strip())
        assert isinstance(data, dict)

    def test_decide_json_is_pure(self):
        rc, stdout, stderr = run_cli("decide", "examples/task.json", "--json", stdin_data="yes\n")
        assert rc == 0
        data = json.loads(stdout.strip())
        assert isinstance(data, dict)
        assert "ETHICAL CONDOM" not in stdout

    def test_decide_json_no_ethical_prompt(self):
        """Regression: --json must not emit the interactive ethical banner."""
        rc, stdout, stderr = run_cli("decide", "examples/task.json", "--json", stdin_data="yes\n")
        assert rc == 0
        assert "ETHICAL CONDOM" not in stdout
        assert "Proceed?" not in stdout
        data = json.loads(stdout.strip())
        assert data["decision"] == "ACCEPT"


# ---------------------------------------------------------------------------
# Regression: encoding + cwd robustness
# ---------------------------------------------------------------------------

class TestCLIRegression:
    def test_cli_subprocess_unicode_no_crash(self):
        """Regression: Unicode symbols must not crash piped subprocess output."""
        rc_v, out_v, err_v = run_cli("verify")
        assert rc_v == 0
        assert "UnicodeEncodeError" not in err_v

        rc_i, out_i, err_i = run_cli("inspect")
        assert rc_i == 0
        assert "UnicodeEncodeError" not in err_i

    def test_cli_works_from_different_cwd(self):
        """Regression: script-relative default paths must work from any cwd."""
        with tempfile.TemporaryDirectory() as tmpdir:
            rc, stdout, stderr = run_cli("status", cwd=tmpdir)
            assert rc == 0
            assert "OPERATIONAL" in stdout

            rc2, stdout2, stderr2 = run_cli("verify", cwd=tmpdir)
            assert rc2 == 0
            assert "System Integrity: PASS" in stdout2