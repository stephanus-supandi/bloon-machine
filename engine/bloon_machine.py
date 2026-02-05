from engine.loader import load_json, load_yaml
from engine.validator import validate
from engine.ethics import ethical_gate
from engine.formatter import format_result

def decide(task_path, state_path, rules_path):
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

    violations = validate(task, state, rules)
    if violations:
        return {
            "result": "INVALID",
            "violations": violations
        }

    return {
        "result": "VALID"
    }

if __name__ == "__main__":
    print("BLOON_MACHINE — ready")
