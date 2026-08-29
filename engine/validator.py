"""Legacy validator for BLOON_MACHINE - now uses dynamic rule engine."""
from engine.rule_engine import evaluate_rule

def validate(task, state, constraints):
    """Validate task against constraints. Returns list of violated rule IDs (legacy format)."""
    violations = []
    for rule in constraints.get("hard_constraints", []):
        rule_type = rule.get("type", "threshold")
        if rule_type in ("ethical", "deferred"):
            continue
        
        passed, evaluation, violation = evaluate_rule(rule, task, state)
        if not passed:
            violations.append(rule["id"])
    return violations