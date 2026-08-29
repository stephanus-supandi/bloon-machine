"""Structured decision result for BLOON_MACHINE v0.2."""
from enum import Enum

class Decision(Enum):
    ACCEPT = "ACCEPT"
    WARN = "WARN"
    REJECT = "REJECT"

class Severity(Enum):
    HARD = "HARD"
    SOFT = "SOFT"
    INFO = "INFO"

class Evaluation:
    def __init__(self, rule_id, passed, severity, observed=None, limit=None, reason=None):
        self.rule_id = rule_id
        self.passed = passed
        self.severity = severity
        self.observed = observed
        self.limit = limit
        self.reason = reason
    
    def to_dict(self):
        return {
            "rule_id": self.rule_id,
            "passed": self.passed,
            "severity": self.severity.value if self.severity else None,
            "observed": self.observed,
            "limit": self.limit,
            "reason": self.reason,
        }

class Violation:
    def __init__(self, rule_id, severity, reason, observed=None, limit=None):
        self.rule_id = rule_id
        self.severity = severity
        self.reason = reason
        self.observed = observed
        self.limit = limit
    
    def to_dict(self):
        return {
            "rule_id": self.rule_id,
            "severity": self.severity.value,
            "reason": self.reason,
            "observed": self.observed,
            "limit": self.limit,
        }

class DecisionResult:
    def __init__(self, decision, violations=None, evaluations=None, evidence=None):
        self.decision = decision
        self.violations = violations or []
        self.evaluations = evaluations or []
        self.evidence = evidence or {}
    
    def to_dict(self):
        return {
            "decision": self.decision.value,
            "result": "INVALID" if self.decision == Decision.REJECT else "VALID",
            "violations": [v.to_dict() for v in self.violations],
            "evaluations": [e.to_dict() for e in self.evaluations],
            "evidence": self.evidence,
        }