import yaml

class CorrectionGuard:
    def __init__(self, rules_path: str, model_name: str = ""):
        with open(rules_path, "r") as f:
            self.rules = yaml.safe_load(f)

    def verify_action(self, goal: str, action: str, health_data: dict) -> tuple[bool, str]:
        # 1. Hard Safety Whitelist / Blacklist Check (0ms)
        if action in self.rules.get("forbidden_actions", []):
            return False, f"BLOCKED: '{action}' violates zero-data-corruption policy."

        if action not in self.rules.get("allowed_actions", []):
            return False, f"BLOCKED: '{action}' is not a valid recovery action."

        if action == "none":
            return True, "No action required."

        # 2. Ground-Truth State Verification (Prevents Hallucinated Rejections & No-Op Loops)
        m = health_data.get("metrics", {})
        if action == "unlock_db" and not m.get("db_locked"):
            return False, "BLOCKED: Database is not locked."
        if action == "flush_cache" and not m.get("corrupted_cache"):
            return False, "BLOCKED: Cache is not corrupted."
        if action == "reset_pool" and m.get("active_connections", 0) < 85 and m.get("latency_ms", 0) < 500:
            return False, "BLOCKED: Connection pool and latency are within healthy limits."

        return True, f"Verified '{action}' safely resolves active degraded metric."
