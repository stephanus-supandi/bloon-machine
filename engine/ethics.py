def ethical_gate(task):
    required = [
        "consent",
        "isolated",
        "read_only",
        "no_exfiltration",
        "not_production",
        "documented",
        "exit_strategy"
    ]
    missing = [k for k in required if not task.get(k, False)]
    return missing
