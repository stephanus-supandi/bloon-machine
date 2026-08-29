# BLOON_MACHINE v0.2

**Constraint-aware decision engine. Reality does not negotiate.**

BLOON_MACHINE is a small, deterministic decision kernel for evaluating tasks against explicit constraints.

> **A decision is not allowed to pretend that constraints do not exist.**

If a task violates a hard constraint, the kernel rejects it. If a rule cannot be evaluated because required information or configuration is missing, BLOON_MACHINE fails closed rather than silently passing the task.

## What v0.2 provides

- Dynamic YAML-driven rules
- Threshold, contradiction, and presence rules
- `HARD`, `SOFT`, and `INFO` severity
- `ACCEPT`, `WARN`, and `REJECT` decisions
- Fail-closed kernel behavior
- Structured decision results
- Legacy `decide()` API compatibility
- Ethical gate before evaluation
- CLI / HANKER Terminal layer
- Human-readable decision traces
- Pure JSON output for machine integration
- Runtime status, verification, and inspection commands
- Regression tests for CLI, Unicode output, JSON purity, and working-directory independence

## Architecture

```text
                 BLOON_MACHINE
                      |
              +-------+-------+
              |               |
          HANKER CLI       Decision API
              |               |
        +-----+-----+         |
        |           |         |
     ethics     formatter     |
                              |
                       +------+------+
                       |             |
                   validator     rule_engine
                                     |
                              +------+------+
                              |             |
                         Evaluation      Violation
                              |             |
                              +------+------+
                                     |
                               DecisionResult
```

Rules live outside the Python code, so individual rule IDs do not need hard-coded branches.

## Quick Start

From the repository root:

```bash
python cli.py --help
python cli.py status
python cli.py verify
python cli.py inspect
```

Evaluate the example task:

```bash
python cli.py decide examples/task.json
```

For machine-readable output:

```bash
python cli.py decide examples/task.json --json
```

Custom state and rules are supported:

```bash
python cli.py decide examples/task.json --state path/to/state.json --rules path/to/rules.yaml
```

## Decision semantics

### ACCEPT

All evaluated rules pass, or only `INFO` violations exist.

### WARN

At least one `SOFT` violation exists and no `HARD` violation exists.

### REJECT

At least one `HARD` violation exists.

Kernel integrity failures are always treated as `HARD`.

Examples:

- unknown rule type
- unknown operator
- missing required task data
- missing required state data
- missing rule configuration
- invalid rule configuration

This is intentional fail-closed behavior.

## Ethical Gate

Before normal rule evaluation, the task must satisfy:

- consent
- isolation
- read-only operation
- no exfiltration
- not production
- documentation
- exit / rollback strategy

A missing requirement causes an ethical rejection.

## CLI

```text
python cli.py <command> [options]

Commands:
  decide <task.json>    Evaluate a task against constraints
  status                Show system component status
  verify                Run self-integrity checks
  inspect               Show runtime structure
  version               Show version
```

JSON mode does not emit the interactive ethical prompt, keeping stdout machine-readable.

## Testing

Run the complete suite:

```bash
python -m pytest tests/ -v --tb=short
```

Or compact:

```bash
python -m pytest tests/ -q
```

The v0.2 regression baseline covers the decision engine, fail-closed behavior, severity semantics, legacy compatibility, CLI commands, JSON purity, Unicode handling, and execution from a different working directory.

## Repository layout

```text
BLOON_MACHINE/
├── cli.py
├── engine/
│   ├── bloon_machine.py
│   ├── ethics.py
│   ├── formatter.py
│   ├── loader.py
│   ├── result.py
│   ├── rule_engine.py
│   ├── validator.py
│   └── __init__.py
├── examples/
│   └── task.json
├── rules/
│   └── hard_constraints.yaml
├── state/
│   └── bloon_state.json
├── tests/
│   ├── test_bloon_machine.py
│   └── test_cli.py
├── ETHICAL_CONDOM.md
├── MANIFESTO.md
└── README.md
```

Generated caches and local tooling directories are excluded through `.gitignore`.

## Version

**BLOON_MACHINE v0.2**

Bootstrap constraint/decision kernel and HANKER Terminal layer.

The system is deliberately small.

More complexity is not automatically more intelligence.

---

**Reality does not negotiate.**
