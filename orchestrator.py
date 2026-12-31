import asyncio
import time
import yaml
import httpx

from brain.fast_reflex import evaluate_reflex
from brain.slow_thinker import diagnose_and_plan
from brain.correction_guard import CorrectionGuard
from brain.affective_state import AffectiveState
from memory.state_store import StateStore

BASE_URL = "http://127.0.0.1:8000"

class AutonomyOrchestrator:
    def __init__(self, goal: str, config_path: str = "config/models.yaml"):
        self.goal = goal
        with open(config_path, "r") as f:
            self.cfg = yaml.safe_load(f)

        self.fast_model = self.cfg["ollama"]["fast_model"]
        self.slow_model = self.cfg["ollama"]["slow_model"]
        self.max_retries = self.cfg["thresholds"]["max_reflex_retries"]

        self.guard = CorrectionGuard("config/safety_rules.yaml", self.fast_model)
        self.emotion = AffectiveState()
        self.memory = StateStore()
        self.slow_thinking_active = False

    async def execute_recovery(self, client: httpx.AsyncClient, action: str) -> bool:
        if action == "none":
            return True
        endpoint_map = {
            "unlock_db": "/admin/recover/unlock_db",
            "flush_cache": "/admin/recover/flush_cache",
            "reset_pool": "/admin/recover/reset_pool",
        }
        url = f"{BASE_URL}{endpoint_map[action]}"
        resp = await client.post(url, timeout=5.0)
        return resp.status_code == 200

    async def trigger_slow_thinker(self, client: httpx.AsyncClient, health_data: dict, banned_action: str | None):
        if self.slow_thinking_active:
            return
        self.slow_thinking_active = True
        print(f"\n🧠 [SLOW THINKER] Waking deepseek-r1 ({self.emotion.summary()})...")

        start = time.perf_counter()
        try:
            failure_context = list(self.memory.recent_failures)
            if banned_action:
                failure_context.append({"banned_due_to_frustration": banned_action})

            plan = await asyncio.to_thread(
                diagnose_and_plan, self.slow_model, health_data, failure_context
            )
            latency_ms = (time.perf_counter() - start) * 1000
            action = plan.get("recommended_action", "none")
            print(f"🧠 [SLOW THINKER] Diagnosis: {plan.get('diagnosis')} -> Action: '{action}' ({latency_ms:.0f}ms)")

            approved, guard_reason = await asyncio.to_thread(
                self.guard.verify_action, self.goal, action, health_data
            )
            if approved:
                success = await self.execute_recovery(client, action)
                self.memory.log_decision("slow_thinker", action, True, latency_ms, "recovered" if success else "failed")
                if success:
                    print(f"✅ [RECOVERY] Slow Thinker restored system via '{action}'!\n")
                    self.memory.reset_failures()
                    self.emotion.update(is_degraded=False, action_failed=False, last_action=action, latency_ms=latency_ms)
            else:
                print(f"🛡️ [CORRECTION GUARD] Blocked Slow Thinker: {guard_reason}\n")
                self.memory.log_decision("slow_thinker", action, False, latency_ms, guard_reason)
        finally:
            self.slow_thinking_active = False

    async def run(self):
        print(f"🚀 [ORCHESTRATOR] Mission started: '{self.goal}'")
        async with httpx.AsyncClient() as client:
            while True:
                mods = self.emotion.get_modifiers()
                try:
                    resp = await client.get(f"{BASE_URL}/health", timeout=3.0)
                    health_data = resp.json()
                except Exception as e:
                    print(f"⚠️ [ORCHESTRATOR] Waiting for mock_service: {e}")
                    await asyncio.sleep(mods["loop_interval"])
                    continue

                if health_data["status"] == "healthy":
                    self.memory.reset_failures()
                    self.emotion.update(is_degraded=False, action_failed=False, last_action="none", latency_ms=0)
                    await asyncio.sleep(self.emotion.get_modifiers()["loop_interval"])
                    continue

                # System is degraded -> Update Anxiety & inspect modifiers
                self.emotion.update(is_degraded=True, action_failed=False, last_action="none", latency_ms=0)
                mods = self.emotion.get_modifiers()
                print(f"🚨 [DEGRADED] [{self.emotion.summary()}] Metrics: {health_data['metrics']}")

                start = time.perf_counter()
                reflex = await asyncio.to_thread(evaluate_reflex, self.fast_model, health_data)
                latency_ms = (time.perf_counter() - start) * 1000

                action = reflex.get("action", "none")
                confidence = float(reflex.get("confidence", 0.0))
                print(f"⚡ [FAST REFLEX] Proposed '{action}' (conf: {confidence:.2f}, {latency_ms:.0f}ms) - {reflex.get('reason')}")

                # Frustration Override: Block action if it already failed repeatedly
                if mods["banned_action"] and action == mods["banned_action"]:
                    print(f"😤 [FRUSTRATION PIVOT] Suppressing repeated action '{action}' -> forcing Slow Thinker!")
                    action = "none"

                # Track silent inaction or failed triage
                triage_failed = (action == "none")
                if triage_failed:
                    self.memory.record_failure("none", "Reflex proposed 'none' or suppressed by frustration")

                self.emotion.update(is_degraded=True, action_failed=triage_failed, last_action=action, latency_ms=latency_ms)
                mods = self.emotion.get_modifiers()

                # Escalate to Slow Thinker unless Fatigue is critically high
                should_escalate = (
                    confidence < 0.6
                    or self.memory.consecutive_failures >= self.max_retries
                    or mods["force_pivot"]
                )
                if should_escalate:
                    if mods["conserve_compute"]:
                        print(f"😴 [FATIGUE GUARD] CPU fatigue high ({self.emotion.fatigue:.2f}) — deferring Slow Thinker wake-up.")
                    else:
                        asyncio.create_task(self.trigger_slow_thinker(client, health_data, mods["banned_action"]))

                # Execute valid reflex action immediately
                if action != "none" and confidence >= 0.6:
                    approved, guard_reason = await asyncio.to_thread(
                        self.guard.verify_action, self.goal, action, health_data
                    )
                    if approved:
                        success = await self.execute_recovery(client, action)
                        self.memory.log_decision("fast_reflex", action, True, latency_ms, "executed")
                        if success:
                            print(f"✅ [RECOVERY] Fast Reflex healed system via '{action}'!")
                            self.emotion.update(is_degraded=False, action_failed=False, last_action=action, latency_ms=latency_ms)
                        else:
                            self.memory.record_failure(action, "Endpoint call failed")
                            self.emotion.update(is_degraded=True, action_failed=True, last_action=action, latency_ms=latency_ms)
                    else:
                        print(f"🛡️ [CORRECTION GUARD] Blocked Fast Reflex: {guard_reason}")
                        self.memory.log_decision("fast_reflex", action, False, latency_ms, guard_reason)
                        self.memory.record_failure(action, guard_reason)
                        self.emotion.update(is_degraded=True, action_failed=True, last_action=action, latency_ms=latency_ms)

                await asyncio.sleep(self.emotion.get_modifiers()["loop_interval"])
