def validate(task, state, constraints):
    violations = []

    for c in constraints["hard_constraints"]:
        cid = c["id"]

        if cid == "no_free_energy":
            if task.get("energy_required", 0) > state.get("energy", 0):
                violations.append(cid)

        if cid == "no_time_overlap":
            if task.get("time_required", 0) > state.get("time_available", 0):
                violations.append(cid)

        if cid == "no_self_contradiction":
            if task.get("goal") == task.get("negates"):
                violations.append(cid)

    return violations
