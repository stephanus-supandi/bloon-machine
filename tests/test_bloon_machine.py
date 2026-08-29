"""Test suite for BLOON_MACHINE v0.2 — Fail-closed verification."""
import pytest
import json
import tempfile
import os
from pathlib import Path
from engine.bloon_machine import decide, decide_structured
from engine.validator import validate
from engine.ethics import ethical_gate
from engine.rule_engine import evaluate_rule
from engine.result import Decision, Severity

# ============================================================
# P0: IMPORT TESTS
# ============================================================
class TestImports:
    def test_import_all_modules(self):
        import engine.bloon_machine
        import engine.validator
        import engine.ethics
        import engine.loader
        import engine.rule_engine
        import engine.result
        import engine.formatter
        assert True

# ============================================================
# ETHICAL GATE TESTS
# ============================================================
class TestEthicalGate:
    def test_all_present(self):
        task = {"consent": True, "isolated": True, "read_only": True,
                "no_exfiltration": True, "not_production": True,
                "documented": True, "exit_strategy": True}
        assert ethical_gate(task) == []

    def test_missing_consent(self):
        task = {"consent": False, "isolated": True, "read_only": True,
                "no_exfiltration": True, "not_production": True,
                "documented": True, "exit_strategy": True}
        assert "consent" in ethical_gate(task)

    def test_missing_multiple(self):
        task = {"consent": False, "isolated": False}
        missing = ethical_gate(task)
        assert "consent" in missing
        assert "isolated" in missing

# ============================================================
# FAIL-CLOSED TESTS (CRITICAL)
# ============================================================
class TestFailClosedBehavior:
    def test_unknown_rule_type_rejects(self):
        rule = {"id": "quantum_bullshit", "type": "quantum_bullshit", "severity": "INFO"}
        passed, ev, viol = evaluate_rule(rule, {}, {})
        assert passed is False
        assert viol is not None
        assert viol.severity == Severity.HARD
        assert "unknown type" in viol.reason.lower()

    def test_missing_task_field_rejects(self):
        rule = {"id": "test", "type": "threshold", "severity": "INFO",
                "task_field": "energy_required", "state_field": "energy", "operator": "le"}
        task = {}
        state = {"energy": 10}
        passed, ev, viol = evaluate_rule(rule, task, state)
        assert passed is False
        assert viol is not None
        assert viol.severity == Severity.HARD
        assert "missing" in viol.reason.lower()

    def test_missing_state_field_rejects(self):
        rule = {"id": "test", "type": "threshold", "severity": "INFO",
                "task_field": "energy_required", "state_field": "energy", "operator": "le"}
        task = {"energy_required": 5}
        state = {}
        passed, ev, viol = evaluate_rule(rule, task, state)
        assert passed is False
        assert viol is not None
        assert viol.severity == Severity.HARD
        assert "missing" in viol.reason.lower()

    def test_missing_rule_config_rejects(self):
        rule = {"id": "test", "type": "threshold", "severity": "INFO"}
        passed, ev, viol = evaluate_rule(rule, {"req": 5}, {"avail": 10})
        assert passed is False
        assert viol is not None
        assert viol.severity == Severity.HARD
        assert "misconfigured" in viol.reason.lower()

    def test_unknown_operator_rejects(self):
        rule = {"id": "test", "type": "threshold", "severity": "INFO",
                "task_field": "req", "state_field": "avail", "operator": "quantum"}
        passed, ev, viol = evaluate_rule(rule, {"req": 5}, {"avail": 10})
        assert passed is False
        assert viol is not None
        assert viol.severity == Severity.HARD
        assert "unknown operator" in viol.reason.lower()

    def test_presence_missing_config_rejects(self):
        rule = {"id": "test", "type": "presence", "severity": "HARD"}
        passed, ev, viol = evaluate_rule(rule, {"some_field": "value"}, {})
        assert passed is False
        assert viol is not None
        assert viol.severity == Severity.HARD

# ============================================================
# CONTRADICTION SEMANTICS TESTS (NEW CONTRACT)
# ============================================================
class TestContradictionSemantics:
    def test_contradiction_missing_task_negates_passes(self):
        """Case A: Missing negates field in task means no contradiction -> PASS."""
        rule = {"id": "test", "type": "contradiction", "severity": "HARD",
                "task_field": "goal", "negates_field": "negates"}
        task = {"goal": "build"}
        passed, ev, viol = evaluate_rule(rule, task, {})
        assert passed is True
        assert viol is None
        assert "no negation evidence" in ev.reason.lower() or "no contradiction" in ev.reason.lower()

    def test_contradiction_different_negates_passes(self):
        """Case B: Different goal and negates -> PASS."""
        rule = {"id": "test", "type": "contradiction", "severity": "HARD",
                "task_field": "goal", "negates_field": "negates"}
        task = {"goal": "build", "negates": "destroy"}
        passed, ev, viol = evaluate_rule(rule, task, {})
        assert passed is True
        assert viol is None

    def test_contradiction_equal_negates_fails(self):
        """Case C: Equal goal and negates -> FAIL."""
        rule = {"id": "test", "type": "contradiction", "severity": "HARD",
                "task_field": "goal", "negates_field": "negates"}
        task = {"goal": "build", "negates": "build"}
        passed, ev, viol = evaluate_rule(rule, task, {})
        assert passed is False
        assert viol is not None
        assert viol.severity == Severity.HARD

    def test_contradiction_missing_rule_config_rejects(self):
        """Case D: Contradiction rule missing negates_field in config -> KERNEL ERROR -> HARD."""
        rule = {"id": "test", "type": "contradiction", "severity": "HARD",
                "task_field": "goal"} # missing negates_field
        task = {"goal": "build"}
        passed, ev, viol = evaluate_rule(rule, task, {})
        assert passed is False
        assert viol is not None
        assert viol.severity == Severity.HARD
        assert "misconfigured" in viol.reason.lower()

# ============================================================
# SEVERITY SEMANTICS TESTS
# ============================================================
class TestSeveritySemantics:
    def test_hard_violation_rejects(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            task = os.path.join(tmpdir, "t.json")
            state = os.path.join(tmpdir, "s.json")
            rules = os.path.join(tmpdir, "r.yaml")
            with open(task, "w") as f:
                json.dump({"goal": "test", "energy_required": 100, "consent": True, "isolated": True, "read_only": True, "no_exfiltration": True, "not_production": True, "documented": True, "exit_strategy": True}, f)
            with open(state, "w") as f:
                json.dump({"energy": 10}, f)
            with open(rules, "w") as f:
                f.write("hard_constraints:\n  - id: hard_rule\n    type: threshold\n    severity: HARD\n    task_field: energy_required\n    state_field: energy\n    operator: le\n")
            res = decide_structured(task, state, rules)
            assert res.decision == Decision.REJECT
            assert res.to_dict()["result"] == "INVALID"

    def test_soft_violation_warns(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            task = os.path.join(tmpdir, "t.json")
            state = os.path.join(tmpdir, "s.json")
            rules = os.path.join(tmpdir, "r.yaml")
            with open(task, "w") as f:
                json.dump({"goal": "test", "energy_required": 100, "consent": True, "isolated": True, "read_only": True, "no_exfiltration": True, "not_production": True, "documented": True, "exit_strategy": True}, f)
            with open(state, "w") as f:
                json.dump({"energy": 10}, f)
            with open(rules, "w") as f:
                f.write("hard_constraints:\n  - id: soft_rule\n    type: threshold\n    severity: SOFT\n    task_field: energy_required\n    state_field: energy\n    operator: le\n")
            res = decide_structured(task, state, rules)
            assert res.decision == Decision.WARN
            assert res.to_dict()["result"] == "VALID"

    def test_info_violation_accepts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            task = os.path.join(tmpdir, "t.json")
            state = os.path.join(tmpdir, "s.json")
            rules = os.path.join(tmpdir, "r.yaml")
            with open(task, "w") as f:
                json.dump({"goal": "test", "energy_required": 100, "consent": True, "isolated": True, "read_only": True, "no_exfiltration": True, "not_production": True, "documented": True, "exit_strategy": True}, f)
            with open(state, "w") as f:
                json.dump({"energy": 10}, f)
            with open(rules, "w") as f:
                f.write("hard_constraints:\n  - id: info_rule\n    type: threshold\n    severity: INFO\n    task_field: energy_required\n    state_field: energy\n    operator: le\n")
            res = decide_structured(task, state, rules)
            assert res.decision == Decision.ACCEPT
            assert res.to_dict()["result"] == "VALID"

    def test_no_violation_accepts(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            task = os.path.join(tmpdir, "t.json")
            state = os.path.join(tmpdir, "s.json")
            rules = os.path.join(tmpdir, "r.yaml")
            with open(task, "w") as f:
                json.dump({"goal": "test", "energy_required": 5, "consent": True, "isolated": True, "read_only": True, "no_exfiltration": True, "not_production": True, "documented": True, "exit_strategy": True}, f)
            with open(state, "w") as f:
                json.dump({"energy": 10}, f)
            with open(rules, "w") as f:
                f.write("hard_constraints:\n  - id: hard_rule\n    type: threshold\n    severity: HARD\n    task_field: energy_required\n    state_field: energy\n    operator: le\n")
            res = decide_structured(task, state, rules)
            assert res.decision == Decision.ACCEPT
            assert res.to_dict()["result"] == "VALID"

# ============================================================
# LEGACY COMPATIBILITY TESTS
# ============================================================
class TestLegacyCompatibility:
    def test_legacy_valid_result(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            task = os.path.join(tmpdir, "t.json")
            state = os.path.join(tmpdir, "s.json")
            rules = os.path.join(tmpdir, "r.yaml")
            with open(task, "w") as f:
                json.dump({"goal": "test", "energy_required": 5, "consent": True, "isolated": True, "read_only": True, "no_exfiltration": True, "not_production": True, "documented": True, "exit_strategy": True}, f)
            with open(state, "w") as f:
                json.dump({"energy": 10}, f)
            with open(rules, "w") as f:
                f.write("hard_constraints:\n  - id: no_free_energy\n    type: threshold\n    severity: HARD\n    task_field: energy_required\n    state_field: energy\n    operator: le\n")
            res = decide(task, state, rules)
            assert res["result"] == "VALID"

    def test_legacy_invalid_result(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            task = os.path.join(tmpdir, "t.json")
            state = os.path.join(tmpdir, "s.json")
            rules = os.path.join(tmpdir, "r.yaml")
            with open(task, "w") as f:
                json.dump({"goal": "test", "energy_required": 100, "consent": True, "isolated": True, "read_only": True, "no_exfiltration": True, "not_production": True, "documented": True, "exit_strategy": True}, f)
            with open(state, "w") as f:
                json.dump({"energy": 10}, f)
            with open(rules, "w") as f:
                f.write("hard_constraints:\n  - id: no_free_energy\n    type: threshold\n    severity: HARD\n    task_field: energy_required\n    state_field: energy\n    operator: le\n")
            res = decide(task, state, rules)
            assert res["result"] == "INVALID"
            assert "violations" in res
            assert "no_free_energy" in res["violations"]

    def test_legacy_ethical_rejection(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            task = os.path.join(tmpdir, "t.json")
            state = os.path.join(tmpdir, "s.json")
            rules = os.path.join(tmpdir, "r.yaml")
            with open(task, "w") as f:
                json.dump({"goal": "test", "consent": False}, f)
            with open(state, "w") as f:
                json.dump({}, f)
            with open(rules, "w") as f:
                f.write("hard_constraints: []\n")
            res = decide(task, state, rules)
            assert res["result"] == "INVALID"
            assert "ethical_condom" in res["violations"]
            assert "missing" in res

    def test_decide_signature_preserved(self):
        with tempfile.TemporaryDirectory() as tmpdir:
            task = os.path.join(tmpdir, "t.json")
            state = os.path.join(tmpdir, "s.json")
            rules = os.path.join(tmpdir, "r.yaml")
            with open(task, "w") as f:
                json.dump({"goal": "test", "consent": True, "isolated": True, "read_only": True, "no_exfiltration": True, "not_production": True, "documented": True, "exit_strategy": True}, f)
            with open(state, "w") as f:
                json.dump({}, f)
            with open(rules, "w") as f:
                f.write("hard_constraints: []\n")
            res = decide(task, state, rules)
            assert isinstance(res, dict)

# ============================================================
# RULE ENGINE DIRECT TESTS
# ============================================================
class TestRuleEngine:
    def test_threshold_pass(self):
        rule = {"id": "test", "type": "threshold", "severity": "HARD", "task_field": "req", "state_field": "avail", "operator": "le"}
        passed, ev, viol = evaluate_rule(rule, {"req": 5}, {"avail": 10})
        assert passed is True and viol is None

    def test_threshold_fail(self):
        rule = {"id": "test", "type": "threshold", "severity": "HARD", "task_field": "req", "state_field": "avail", "operator": "le"}
        passed, ev, viol = evaluate_rule(rule, {"req": 10}, {"avail": 5})
        assert passed is False and viol is not None

    def test_presence_pass(self):
        rule = {"id": "test", "type": "presence", "severity": "HARD", "task_field": "field"}
        passed, ev, viol = evaluate_rule(rule, {"field": "value"}, {})
        assert passed is True and viol is None

    def test_presence_fail(self):
        rule = {"id": "test", "type": "presence", "severity": "HARD", "task_field": "field"}
        passed, ev, viol = evaluate_rule(rule, {}, {})
        assert passed is False and viol is not None

    def test_invalid_severity_defaults_to_hard(self):
        rule = {"id": "test", "type": "threshold", "severity": "INVALID_SEVERITY", "task_field": "req", "state_field": "avail", "operator": "le"}
        passed, ev, viol = evaluate_rule(rule, {"req": 10}, {"avail": 5})
        assert viol.severity == Severity.HARD

if __name__ == "__main__":
    pytest.main([__file__, "-v"])