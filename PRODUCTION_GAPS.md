cat << 'EOF' > PRODUCTION_GAPS.md
# Production Readiness Audit: Scaling `v0.5` to Real-World Systems

While `v0.5-stable-loop` validates the core Fast/Slow autonomy loop locally, it relies on deliberate prototype shortcuts. Below are the critical architectural, reliability, and security gaps in the current codebase that must be fixed before connecting this agent to real infrastructure or hardware.

---

## 1. Environment & Observation Layer (`environment/` & `orchestrator.py`)

* **Hardcoded Rule-Based Pre-Filtering (`brain/fast_reflex.py`):**
  * *Current Shortcut:* `evaluate_reflex()` uses hardcoded `if/else` thresholds (`active_connections >= 85`) to pre-extract fault labels before calling the LLM—meaning the Python wrapper is doing the detection, not the model.
  * *Production Fix:* Replace hardcoded Python rules with **learned anomaly detectors** (e.g., Isolation Forests, time-series autoencoders, or Prometheus/OpenTelemetry alerting streams) so the system detects *unknown* anomalies without pre-written rules.
* **Polling Over HTTP (`orchestrator.py`):**
  * *Current Shortcut:* Polling `GET /health` every `2.0s` misses transient sub-second spikes and wastes CPU cycles when healthy.
  * *Production Fix:* Switch to an **event-driven pub/sub architecture** (Kafka, NATS, or ROS 2 topics for robotics) where sensor/metric streams push anomaly events immediately on threshold breach.
* **Single-Node In-Memory State (`environment/mock_service.py`):**
  * *Current Shortcut:* `STATE` is a global Python dictionary and SQLite runs `:memory:`. Restarting the process wipes all state.
  * *Production Fix:* Externalize state into distributed stores (Redis/etcd for locks, PostgreSQL/TimescaleDB for persistent transactional and telemetry state).

---

## 2. Cognition & Execution Layer (`brain/` & `orchestrator.py`)

* **Single-Action Bottleneck (`brain/slow_thinker.py`):**
  * *Current Shortcut:* `Slow Thinker` outputs only one `recommended_action` at a time, forcing multiple slow cycles when cascading faults hit together.
  * *Production Fix:* Upgrade to **DAG / multi-step plan generation** with post-step verification and automatic rollback if step *N* degrades health further.
* **Race Conditions Between Fast & Slow Loops (`orchestrator.py`):**
  * *Current Shortcut:* `Fast Reflex` and `Slow Thinker` can both fire recovery actions concurrently without distributed locking, risking conflicting mutations on the same resource.
  * *Production Fix:* Implement **lease-based resource locking** and idempotency keys on every action so `Slow Thinker` acquires exclusive control over a subsystem while executing a multi-step plan.
* **Synchronous Thread Blocking on Local Ollama (`orchestrator.py`):**
  * *Current Shortcut:* Using `asyncio.to_thread(ollama.chat, ...)` ties up local CPU threads and provides no hard cancellation if an LLM hangs.
  * *Production Fix:* Use native async HTTP clients (`ollama.AsyncClient` or `vLLM` OpenAI-compatible async endpoints) with strict `asyncio.wait_for(..., timeout=...)` cancellation budgets and circuit breakers.

---

## 3. Safety & Verification Layer (`brain/correction_guard.py`)

* **Static Whitelist Without Rate/Blast-Radius Limits:**
  * *Current Shortcut:* `correction_guard.py` checks static action names (`allowed_actions`) and current boolean flags, but does not enforce the `max_actions_per_minute` constraint defined in `safety_rules.yaml`.
  * *Production Fix:* Add **sliding-window rate limiters**, cooldown timers per action (preventing rapid `reset_pool` flapping), and human-in-the-loop approval gates for high-blast-radius actions.
* **No Dry-Run / Simulation Verification:**
  * *Current Shortcut:* Approved actions execute directly against the target service.
  * *Production Fix:* Introduce a **shadow/canary dry-run step** (or physics forward-model check in robotics) to simulate state changes before committing mutations to production.
* **Unauthenticated Admin Endpoints (`environment/mock_service.py`):**
  * *Current Shortcut:* `/admin/recover/*` and `/admin/dangerous/wipe_db` have zero authentication or RBAC.
  * *Production Fix:* Enforce short-lived scoped tokens (mTLS / OAuth2) so the `Fast Reflex` agent physically lacks permissions to call destructive endpoints even if `Correction Guard` has a bug.

---

## 4. Memory, Observability & Evaluation (`memory/` & `scripts/`)

* **Unbounded SQLite Growth & No Telemetry Export:**
  * *Current Shortcut:* `memory/state_store.py` writes directly to a local SQLite file with no rotation, indexing, or structured tracing.
  * *Production Fix:* Instrument every module with **OpenTelemetry traces** (linking `Fast Reflex` -> `Correction Guard` -> `Slow Thinker` spans) exported to Prometheus/Grafana or Langfuse, and prune/archive old SQLite logs.
* **No Regression / Chaos Benchmark Suite:**
  * *Current Shortcut:* Faults are injected randomly (`random.choice`), making it hard to compare two model versions on the exact same failure sequence.
  * *Production Fix:* Build **deterministic chaos scenarios** (seeded fault timelines) in CI/CD so every prompt, model, or guardrail change is scored against identical failure benchmarks (MTTR, false-positive block rate, and token cost per incident).

---

## Priority Order for Refactoring
1. **Enforce cooldowns & rate limits** in `correction_guard.py` (prevents flapping).
2. **Add seeded deterministic chaos scenarios** for repeatable benchmarking.
3. **Replace `asyncio.to_thread` with native `AsyncClient` + hard timeouts.**
4. **Upgrade `Slow Thinker` to ordered multi-step plans with resource locks.**
EOF



