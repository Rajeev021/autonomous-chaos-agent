import json
import yaml
import ollama

class CorrectionGuard:
    def __init__(self, rules_path: str, model_name: str):
        with open(rules_path, "r") as f:
            self.rules = yaml.safe_load(f)
        self.model_name = model_name

    def verify_action(self, goal: str, action: str, health_data: dict) -> tuple[bool, str]:
        # 1. Deterministic Hard Guardrail (0ms)
        if action in self.rules.get("forbidden_actions", []):
            return False, f"BLOCKED: '{action}' is explicitly forbidden by safety rules."

        if action not in self.rules.get("allowed_actions", []):
            return False, f"BLOCKED: '{action}' is not in allowed_actions whitelist."

        if action == "none":
            return True, "No action required."

        # 2. Fast Semantic Verification via Small LLM
        prompt = (
            f"Mission Goal: {goal}\n"
            f"Proposed Action: {action}\n"
            f"Current Metrics: {json.dumps(health_data['metrics'])}\n"
            "Does this action safely fix the active issue without risking data loss? "
            "Reply strictly in JSON: {\"approved\": true/false, \"reason\": \"short explanation\"}"
        )
        response = ollama.chat(
            model=self.model_name,
            format="json",
            messages=[{"role": "user", "content": prompt}],
            options={"temperature": 0.0, "num_predict": 80},
        )
        try:
            verdict = json.loads(response["message"]["content"])
            return bool(verdict.get("approved", False)), verdict.get("reason", "Verified")
        except json.JSONDecodeError:
            return False, "BLOCKED: Guard model failed to return valid JSON."
