"""BLOON_MACHINE v0.2 - Decision kernel."""
from engine.loader import load_json, load_yaml
from engine.validator import validate
from engine.ethics import ethical_gate
from engine.rule_engine import evaluate_rule
from engine.result import DecisionResult, Decision, Severity, Violation


def _evaluate_all(task, state, rules):
    """Evaluate all rules and return structured DecisionResult."""
    evaluations = []
    violations = []
    
    for rule in rules.get("hard_constraints", []):
        rule_type = rule.get("type", "threshold")
        if rule_type in ("ethical", "deferred"):
            continue
        
        passed, evaluation, violation = evaluate_rule(rule, task, state)
        if evaluation:
            evaluations.append(evaluation)
        if violation:
            violations.append(violation)
    
    # Determine decision based on severity
    decision = Decision.ACCEPT
    for v in violations:
        if v.severity == Severity.HARD:
            decision = Decision.REJECT
            break
        elif v.severity == Severity.SOFT:
            decision = Decision.WARN
    
    return DecisionResult(
        decision=decision,
        violations=violations,
        evaluations=evaluations,
        evidence={"task": task, "state": state}
    )


def decide(task_path, state_path, rules_path):
    """Legacy API - returns dict for backward compatibility."""
    task = load_json(task_path)
    state = load_json(state_path)
    rules = load_yaml(rules_path)
    
    ethical_missing = ethical_gate(task)
    if ethical_missing:
        return {
            "result": "INVALID",
            "violations": ["ethical_condom"],
            "missing": ethical_missing
        }
    
    structured = _evaluate_all(task, state, rules)
    
    if structured.decision == Decision.REJECT:
        return {
            "result": "INVALID",
            "violations": [v.rule_id for v in structured.violations]
        }
    else:
        return {"result": "VALID"}


def decide_structured(task_path, state_path, rules_path):
    """New API - returns structured DecisionResult."""
    task = load_json(task_path)
    state = load_json(state_path)
    rules = load_yaml(rules_path)
    
    ethical_missing = ethical_gate(task)
    if ethical_missing:
        return DecisionResult(
            decision=Decision.REJECT,
            violations=[Violation(
                rule_id="ethical_condom",
                severity=Severity.HARD,
                reason="Missing ethical requirements",
                observed=ethical_missing,
                limit="all required"
            )],
            evaluations=[],
            evidence={"task": task, "missing": ethical_missing}
        )
    
    return _evaluate_all(task, state, rules)


if __name__ == "__main__":
    print("BLOON_MACHINE v0.2 ready")