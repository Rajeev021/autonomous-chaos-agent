class AffectiveState:
    def __init__(self):
        self.anxiety = 0.1      # 0.0 (calm) -> 1.0 (high alert / rapid polling)
        self.frustration = 0.0  # 0.0 (patient) -> 1.0 (stuck in loop / force pivot)
        self.fatigue = 0.0      # 0.0 (fresh) -> 1.0 (CPU overloaded / conserve compute)
        self.banned_action = None

    def update(self, is_degraded: bool, action_failed: bool, last_action: str, latency_ms: float):
        # 1. Anxiety rises during outages, decays when system is healthy
        if is_degraded:
            self.anxiety = min(1.0, round(self.anxiety + 0.30, 2))
        else:
            self.anxiety = max(0.0, round(self.anxiety - 0.15, 2))
            self.banned_action = None

        # 2. Frustration rises if an action fails to heal or gets blocked
        if action_failed:
            self.frustration = min(1.0, round(self.frustration + 0.40, 2))
            if self.frustration >= 0.75 and last_action != "none":
                self.banned_action = last_action
        else:
            self.frustration = max(0.0, round(self.frustration - 0.25, 2))

        # 3. Fatigue tracks CPU inference strain on Intel i5
        if latency_ms > 4000:
            self.fatigue = min(1.0, round(self.fatigue + 0.25, 2))
        else:
            self.fatigue = max(0.0, round(self.fatigue - 0.10, 2))

    def get_modifiers(self) -> dict:
        return {
            "loop_interval": 0.5 if self.anxiety >= 0.6 else 2.0,
            "force_pivot": self.frustration >= 0.75,
            "conserve_compute": self.fatigue >= 0.75,
            "banned_action": self.banned_action,
        }

    def summary(self) -> str:
        return f"Anxiety={self.anxiety:.2f}, Frustration={self.frustration:.2f}, Fatigue={self.fatigue:.2f}"
