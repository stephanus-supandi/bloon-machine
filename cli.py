"""BLOON_MACHINE CLI v0.2 — HANKER Terminal Layer.

Command-line control interface for BLOON_MACHINE.
Preserves full backward compatibility with the legacy `decide` command.
"""
import sys
import json
import os

from engine import __version__
from engine.bloon_machine import decide_structured
from engine.formatter import format_trace

# ---------------------------------------------------------------------------
# Path robustness: resolve defaults relative to THIS script, not CWD.
# Custom --state / --rules passed on the command line are used verbatim.
# ---------------------------------------------------------------------------
_REPO_ROOT = os.path.dirname(os.path.abspath(__file__))
DEFAULT_STATE_PATH = os.path.join(_REPO_ROOT, "state", "bloon_state.json")
DEFAULT_RULES_PATH = os.path.join(_REPO_ROOT, "rules", "hard_constraints.yaml")

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

WARNING = """
⚠ ETHICAL CONDOM CHECK ⚠
- Consent? Isolated? Read-only?
- No exfiltration?
- Not production?
- Documented?
- Exit strategy ready?
Proceed? (yes/no):
"""

USAGE = f"""\
BLOON_MACHINE v{__version__} — HANKER Terminal

Usage:
  python cli.py <command> [options]

Commands:
  decide <task.json>    Evaluate a task against hard constraints
  status                Show system component status
  verify                Run self-integrity checks
  inspect               Show runtime structure
  version               Show version

Options:
  --help                Show this help message

Run 'python cli.py <command> --help' for command-specific options.
"""


# ---------------------------------------------------------------------------
# Encoding hardening
# ---------------------------------------------------------------------------

def _configure_stdio():
    """Reconfigure stdout/stderr to UTF-8.

    Prevents UnicodeEncodeError when output is piped (e.g. pytest subprocess
    capture on Windows, where the default console code page may not be UTF-8).
    errors='replace' guarantees we never crash on an unencodable character.
    """
    for stream in (sys.stdout, sys.stderr):
        try:
            if hasattr(stream, "reconfigure"):
                stream.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


# ---------------------------------------------------------------------------
# Command: version
# ---------------------------------------------------------------------------

def cmd_version(args):
    """Print the canonical version string."""
    json_output = "--json" in args
    if json_output:
        print(json.dumps({"version": __version__}))
    else:
        print(f"BLOON_MACHINE v{__version__}")


# ---------------------------------------------------------------------------
# Command: status
# ---------------------------------------------------------------------------

def _check_engine_modules():
    """Check that all core engine modules are importable."""
    modules = [
        "engine.bloon_machine",
        "engine.ethics",
        "engine.loader",
        "engine.validator",
        "engine.rule_engine",
        "engine.result",
        "engine.formatter",
    ]
    results = {}
    for mod in modules:
        try:
            __import__(mod)
            results[mod] = True
        except ImportError:
            results[mod] = False
    return results


def cmd_status(args):
    """Show system component status."""
    json_output = "--json" in args

    engine_modules = _check_engine_modules()
    engine_ready = all(engine_modules.values())
    rules_loaded = os.path.isfile(DEFAULT_RULES_PATH)
    state_available = os.path.isfile(DEFAULT_STATE_PATH)
    formatter_ready = engine_modules.get("engine.formatter", False)
    decision_api_ready = engine_modules.get("engine.bloon_machine", False)
    cli_ready = True

    system_operational = (
        engine_ready
        and rules_loaded
        and state_available
        and formatter_ready
        and decision_api_ready
        and cli_ready
    )

    if json_output:
        print(json.dumps({
            "engine": "READY" if engine_ready else "ERROR",
            "rules": "LOADED" if rules_loaded else "MISSING",
            "state": "AVAILABLE" if state_available else "MISSING",
            "formatter": "READY" if formatter_ready else "ERROR",
            "decision_api": "READY" if decision_api_ready else "ERROR",
            "cli": "READY" if cli_ready else "ERROR",
            "system": "OPERATIONAL" if system_operational else "DEGRADED",
        }))
    else:
        print("BLOON_MACHINE STATUS")
        print()
        print(f"Engine:       {'READY' if engine_ready else 'ERROR'}")
        print(f"Rules:        {'LOADED' if rules_loaded else 'MISSING'}")
        print(f"State:        {'AVAILABLE' if state_available else 'MISSING'}")
        print(f"Formatter:    {'READY' if formatter_ready else 'ERROR'}")
        print(f"Decision API: {'READY' if decision_api_ready else 'ERROR'}")
        print(f"CLI:          {'READY' if cli_ready else 'ERROR'}")
        print()
        print(f"System:       {'OPERATIONAL' if system_operational else 'DEGRADED'}")


# ---------------------------------------------------------------------------
# Command: verify
# ---------------------------------------------------------------------------

def _run_verify_checks():
    """Run self-integrity checks. Returns list of (name, passed) tuples."""
    checks = []

    # 1. Core modules import
    try:
        import engine.bloon_machine
        import engine.ethics
        import engine.loader
        import engine.validator
        import engine.rule_engine
        import engine.result
        import engine.formatter
        checks.append(("Core modules import", True))
    except ImportError:
        checks.append(("Core modules import", False))

    # 2. Rule configuration exists
    checks.append(("Rule configuration exists", os.path.isfile(DEFAULT_RULES_PATH)))

    # 3. State file exists
    checks.append(("State file exists", os.path.isfile(DEFAULT_STATE_PATH)))

    # 4. Formatter available
    try:
        from engine.formatter import format_trace
        checks.append(("Formatter available", True))
    except ImportError:
        checks.append(("Formatter available", False))

    # 5. Decision engine available
    try:
        from engine.bloon_machine import decide_structured
        checks.append(("Decision engine available", True))
    except ImportError:
        checks.append(("Decision engine available", False))

    # 6. CLI available (always true since we're running)
    checks.append(("CLI available", True))

    return checks


def cmd_verify(args):
    """Run self-integrity checks."""
    json_output = "--json" in args
    checks = _run_verify_checks()
    all_passed = all(passed for _, passed in checks)

    if json_output:
        print(json.dumps({
            "checks": [
                {"name": name, "passed": passed}
                for name, passed in checks
            ],
            "system_integrity": "PASS" if all_passed else "FAIL",
        }))
    else:
        print("BLOON_MACHINE VERIFY")
        print()
        for name, passed in checks:
            mark = "✓" if passed else "✗"
            print(f"[{mark}] {name}")
        print()
        print(f"System Integrity: {'PASS' if all_passed else 'FAIL'}")

    if not all_passed:
        sys.exit(1)


# ---------------------------------------------------------------------------
# Command: inspect
# ---------------------------------------------------------------------------

def cmd_inspect(args):
    """Show runtime structure. Modules are discovered dynamically from disk."""
    json_output = "--json" in args

    engine_modules = []
    engine_dir = os.path.join(_REPO_ROOT, "engine")
    if os.path.isdir(engine_dir):
        for f in sorted(os.listdir(engine_dir)):
            if f.endswith(".py") and f != "__init__.py":
                engine_modules.append(f[:-3])

    config_files = []
    if os.path.isfile(DEFAULT_RULES_PATH):
        config_files.append("rules")
    if os.path.isfile(DEFAULT_STATE_PATH):
        config_files.append("state")

    if json_output:
        print(json.dumps({
            "engine": engine_modules,
            "configuration": config_files,
            "interface": ["CLI"],
        }))
    else:
        print("BLOON_MACHINE")
        print()
        print("Engine")
        for mod in engine_modules:
            print(f" ├── {mod}")
        print()
        print("Configuration")
        for cfg in config_files:
            print(f" ├── {cfg}")
        print()
        print("Interface")
        print(" └── CLI")


# ---------------------------------------------------------------------------
# Command: decide (legacy — behavior preserved)
# ---------------------------------------------------------------------------

def cmd_decide(args):
    """Evaluate a task against hard constraints. Preserves legacy behavior."""
    if len(args) < 1:
        print("Usage: python cli.py decide <task.json> [--state <state.json>] [--rules <rules.yaml>] [--json]")
        sys.exit(1)

    task_path = args[0]
    state_path = DEFAULT_STATE_PATH
    rules_path = DEFAULT_RULES_PATH
    json_output = False

    i = 1
    while i < len(args):
        if args[i] == "--state" and i + 1 < len(args):
            state_path = args[i + 1]
            i += 2
        elif args[i] == "--rules" and i + 1 < len(args):
            rules_path = args[i + 1]
            i += 2
        elif args[i] == "--json":
            json_output = True
            i += 1
        else:
            print(f"Unknown argument: {args[i]}")
            sys.exit(1)

    # JSON mode: no decorative prompt, no interactive prompt, pure JSON.
    # The ethical gate is still enforced inside decide_structured().
    if json_output:
        result = decide_structured(task_path, state_path, rules_path)
        print(json.dumps(result.to_dict(), indent=2))
        return

    # Interactive mode: ethical confirmation prompt (backward compatible).
    ans = input(WARNING).strip().lower()
    if ans != "yes":
        print("ABORTED.")
        sys.exit(0)

    result = decide_structured(task_path, state_path, rules_path)
    print(format_trace(result.to_dict()))


# ---------------------------------------------------------------------------
# Main router
# ---------------------------------------------------------------------------

def main():
    _configure_stdio()

    if len(sys.argv) < 2:
        print(USAGE)
        sys.exit(1)

    command = sys.argv[1]

    if command == "--help":
        print(USAGE)
        sys.exit(0)
    elif command == "decide":
        cmd_decide(sys.argv[2:])
    elif command == "status":
        cmd_status(sys.argv[2:])
    elif command == "version":
        cmd_version(sys.argv[2:])
    elif command == "verify":
        cmd_verify(sys.argv[2:])
    elif command == "inspect":
        cmd_inspect(sys.argv[2:])
    else:
        print(f"Unknown command: {command}")
        print("Run 'python cli.py --help' for usage.")
        sys.exit(1)


if __name__ == "__main__":
    main()