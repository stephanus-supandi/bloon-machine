import sys
from engine.bloon_machine import decide

WARNING = """
⚠️ ETHICAL CONDOM CHECK ⚠️
- Consent?  Isolated?  Read-only?
- No exfiltration?
- Not production?
- Documented?
- Exit strategy ready?
Proceed? (yes/no): 
"""

if len(sys.argv) < 3 or sys.argv[1] != "decide":
    print("Usage: bloon decide <task.json>")
    sys.exit(1)

ans = input(WARNING).strip().lower()
if ans != "yes":
    print("ABORTED.")
    sys.exit(0)

task_path = sys.argv[2]
result = decide(task_path, "state/bloon_state.json", "rules/hard_constraints.yaml")
print(result)
