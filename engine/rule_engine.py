"""Dynamic rule evaluation engine for BLOON_MACHINE v0.2.

FAIL-CLOSED PRINCIPLE:
- Unknown rule type -> REJECT (kernel cannot evaluate)
- Missing required input data -> REJECT (cannot evaluate)
- Missing required rule config -> REJECT (misconfigured)

KERNEL INTEGRITY ERRORS ALWAYS ESCALATE TO Severity.HARD,
regardless of the declared YAML severity.
"""
from engine.result import Evaluation, Violation, Severity

def evaluate_rule(rule, task, state):
    rule_id = rule["id"]
    rule_type = rule.get("type", "threshold")
    severity_str = rule.get("severity", "HARD")
    
    try:
        severity = Severity[severity_str]
    except KeyError:
        severity = Severity.HARD
    
    if rule_type in ("ethical", "deferred"):
        return True, None, None
    
    if rule_type == "threshold":
        task_field = rule.get("task_field")
        state_field = rule.get("state_field")
        operator = rule.get("operator", "le")
        
        if not task_field or not state_field:
            reason = f"Rule '{rule_id}' misconfigured: missing task_field or state_field"
            evaluation = Evaluation(rule_id, False, Severity.HARD, None, None, reason)
            violation = Violation(rule_id, Severity.HARD, reason, None, None)
            return False, evaluation, violation
        
        if task_field not in task:
            reason = f"Rule '{rule_id}' cannot evaluate: task missing field '{task_field}'"
            evaluation = Evaluation(rule_id, False, Severity.HARD, None, None, reason)
            violation = Violation(rule_id, Severity.HARD, reason, None, None)
            return False, evaluation, violation
        
        if state_field not in state:
            reason = f"Rule '{rule_id}' cannot evaluate: state missing field '{state_field}'"
            evaluation = Evaluation(rule_id, False, Severity.HARD, None, None, reason)
            violation = Violation(rule_id, Severity.HARD, reason, None, None)
            return False, evaluation, violation
        
        task_val = task[task_field]
        state_val = state[state_field]
        
        if operator == "le": passed = task_val <= state_val
        elif operator == "lt": passed = task_val < state_val
        elif operator == "eq": passed = task_val == state_val
        elif operator == "ge": passed = task_val >= state_val
        elif operator == "gt": passed = task_val > state_val
        else:
            reason = f"Rule '{rule_id}' has unknown operator: '{operator}'"
            evaluation = Evaluation(rule_id, False, Severity.HARD, task_val, state_val, reason)
            violation = Violation(rule_id, Severity.HARD, reason, task_val, state_val)
            return False, evaluation, violation
        
        reason = None if passed else f"{task_field} ({task_val}) violates {operator} {state_field} ({state_val})"
        evaluation = Evaluation(rule_id, passed, severity, task_val, state_val, reason)
        violation = None if passed else Violation(rule_id, severity, reason, task_val, state_val)
        return passed, evaluation, violation
    
    elif rule_type == "contradiction":
        task_field = rule.get("task_field")
        negates_field = rule.get("negates_field")
        
        # FAIL-CLOSED: Missing required rule configuration (KERNEL ERROR -> HARD)
        if not task_field or not negates_field:
            reason = f"Rule '{rule_id}' misconfigured: missing task_field or negates_field"
            evaluation = Evaluation(rule_id, False, Severity.HARD, None, None, reason)
            violation = Violation(rule_id, Severity.HARD, reason, None, None)
            return False, evaluation, violation
        
        # FAIL-CLOSED: Missing required task data for the primary field (KERNEL ERROR -> HARD)
        if task_field not in task:
            reason = f"Rule '{rule_id}' cannot evaluate: task missing field '{task_field}'"
            evaluation = Evaluation(rule_id, False, Severity.HARD, None, None, reason)
            violation = Violation(rule_id, Severity.HARD, reason, None, None)
            return False, evaluation, violation
        
        # SEMANTIC FIX: If negates_field is not in task, there is no negation to compare.
        # This is NOT a kernel error. It simply means no contradiction is established. -> PASS
        if negates_field not in task:
            reason = f"No negation evidence supplied in '{negates_field}'; no contradiction established."
            evaluation = Evaluation(rule_id, True, severity, task.get(task_field), None, reason)
            return True, evaluation, None
        
        task_val = task[task_field]
        negates_val = task[negates_field]
        passed = task_val != negates_val
        
        # NORMAL VIOLATION: uses declared severity
        reason = None if passed else f"{task_field} contradicts {negates_field}"
        evaluation = Evaluation(rule_id, passed, severity, task_val, negates_val, reason)
        violation = None if passed else Violation(rule_id, severity, reason, task_val, negates_val)
        return passed, evaluation, violation
    
    elif rule_type == "presence":
        field = rule.get("task_field")
        
        if not field:
            reason = f"Rule '{rule_id}' misconfigured: missing task_field"
            evaluation = Evaluation(rule_id, False, Severity.HARD, None, None, reason)
            violation = Violation(rule_id, Severity.HARD, reason, None, None)
            return False, evaluation, violation
        
        val = task.get(field)
        passed = val is not None and val != "" and val != 0 and val is not False
        
        reason = None if passed else f"{field} is missing or empty"
        evaluation = Evaluation(rule_id, passed, severity, val, "present", reason)
        violation = None if passed else Violation(rule_id, severity, reason, val, "present")
        return passed, evaluation, violation
    
    else:
        reason = f"Rule '{rule_id}' has unknown type: '{rule_type}'. Kernel cannot evaluate."
        evaluation = Evaluation(rule_id, False, Severity.HARD, None, None, reason)
        violation = Violation(rule_id, Severity.HARD, reason, None, None)
        return False, evaluation, violation