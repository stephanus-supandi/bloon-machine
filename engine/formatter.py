"""Presentation helpers for BLOON_MACHINE v0.2."""

def format_trace(result_dict):
    lines = ["DECISION TRACE", ""]
    evidence = result_dict.get("evidence", {})
    task = evidence.get("task", {})
    lines.append(f"Goal: {task.get('goal', 'N/A')}")
    lines.append("")
    
    lines.append("Rules:")
    evaluations = result_dict.get("evaluations", [])
    if evaluations:
        for ev in evaluations:
            status = "✓" if ev["passed"] else "✗"
            lines.append(f"  {status} {ev['rule_id']}")
    else:
        lines.append("  (no rules evaluated)")
    lines.append("")
    
    violations = result_dict.get("violations", [])
    if violations:
        lines.append("Violations:")
        for v in violations:
            lines.append(f"  - {v['rule_id']} ({v['severity']}): {v['reason']}")
        lines.append("")
    
    lines.append(f"Decision: {result_dict.get('decision', 'UNKNOWN')}")
    return "\n".join(lines)