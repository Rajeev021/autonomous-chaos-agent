# Autonomy Architecture & Experiment Log

## Run 001: Baseline LLM-Only Guard & Verbose Prompts (Intel i5 CPU)
* **Git Tag / Commit:** `v0.1-baseline`
* **Hardware / Runtime:** MacBook Pro (Intel Core i5) | Ollama (`qwen2.5:1.5b` + `deepseek-r1:1.5b`)
* **Architecture Setup:**
  * `Fast Reflex`: `qwen2.5:1.5b` (`num_predict=100`, full health JSON + logs)
  * `Correction Guard`: `qwen2.5:1.5b` (LLM semantic check) + YAML whitelist
  * `Slow Thinker`: `deepseek-r1:1.5b` (`num_predict=500`, regex markdown extraction)

### Observed Metrics & Failure Modes
* **Fast Reflex Latency:** `8,667ms – 22,098ms` (too slow for real-time mitigation; occasional JSON truncation).
* **Slow Thinker Latency:** `64,741ms – 75,011ms` (exceeded 500-token budget inside `<think>` block, falling back to default action).
* **Guardrail Accuracy:** **High false-positive rate.** The 1.5B guard model hallucinated that degraded metrics were "healthy" and blocked valid `reset_pool` actions, leading to cascading multi-fault deadlocks (`db_locked` + `corrupted_cache` + `connection_leak`).

### Architectural Decisions for Run 002
1. **Deterministic Guard (`correction_guard.py`):** Replace the slow, hallucinating LLM check with 0ms ground-truth state verification + hard safety rules.
2. **Token & Context Compression (`fast_reflex.py`):** Strip verbose logs from the reflex prompt and cap output to `60` tokens (`<10 word` reason) to stop JSON truncation and cut CPU inference time.
3. **Structured Reasoning Output (`slow_thinker.py`):** Switch `deepseek-r1:1.5b` to native `format="json"` with `num_predict=800` and a deterministic priority fallback.

---

## Run 002: Deterministic Guard & Compressed Reflex Prompt
* **Hardware / Runtime:** MacBook Pro (Intel Core i5) | Ollama (`qwen2.5:1.5b` + `deepseek-r1:1.5b`)
* **Observed Metrics:**
  * **Fast Reflex Latency:** Dropped from `8.6s–22s` down to `1,288ms – 2,743ms` (~8x speedup).
  * **Recovery Success:** 100% instant recovery on `db_lock` and `corrupt_cache`.
  * **New Failure Mode Discovered (Silent Inaction):** `qwen2.5:1.5b` failed threshold math (`active_connections: 98 >= 85`), outputting `action: "none"` with `confidence: 0.95`. Because `orchestrator.py` didn't treat `"none"` during a degraded state as a failure, `Slow Thinker` was never triggered.
* **Fixes for Run 003:**
  1. Add concrete numeric examples in `fast_reflex.py` prompt (`e.g., 98`).
  2. Treat `action == "none"` while `status == "degraded"` as a triage failure in `orchestrator.py` so `Slow Thinker` wakes up automatically.

---

## Run 003: Few-Shot Threshold Examples & Silent-Inaction Escalation
* **Hardware / Runtime:** MacBook Pro (Intel Core i5) | Ollama (`qwen2.5:1.5b` + `deepseek-r1:1.5b`)
* **Observed Metrics:**
  * **Prompt Improvement:** `qwen2.5:1.5b` accurately identified `active_connections: 98` and proposed `reset_pool` (`conf: 0.95`).
  * **Escalation Triggered:** Treating `action: "none"` during a degraded state successfully woke `deepseek-r1:1.5b` after 2 misses.
  * **Two Control-Loop Bugs Discovered:**
    1. **Mutually Exclusive Escalation (`orchestrator.py`):** Using `elif action != "none":` caused the orchestrator to *discard* valid `Fast Reflex` fixes (`reset_pool`, `flush_cache`) whenever `consecutive_failures >= 2` triggered `Slow Thinker`.
    2. **Event-Loop Blocking (`mock_service.py`):** Synchronous `time.sleep()` inside FastAPI middleware froze the server during `latency_spike`, causing `/health` checks to time out (`Waiting for mock_service`).
* **Fixes for Run 004:**
  1. Decouple escalation from execution in `orchestrator.py` (`if action != "none" and confidence >= 0.6:`) so `Fast Reflex` executes valid fixes immediately while `Slow Thinker` runs in parallel.
  2. Replace `time.sleep()` with `await asyncio.sleep()` in `environment/mock_service.py`.

---

## Run 004: Decoupled Escalation & Async Server Middleware
* **Hardware / Runtime:** MacBook Pro (Intel Core i5) | Ollama (`qwen2.5:1.5b` + `deepseek-r1:1.5b`)
* **Observed Metrics:**
  * **Zero Server Timeouts:** Replacing `time.sleep()` with `await asyncio.sleep()` completely eliminated `/health` timeouts.
  * **Parallel Recovery Worked:** `Fast Reflex` healed `corrupt_cache` (`1,870ms`) and `connection_leak` (`reset_pool`) even while `Slow Thinker` was active.
  * **New Failure Modes Discovered:**
    1. **Attention Dilution in 1.5B Model:** Passing all 6 raw metrics caused `qwen2.5:1.5b` to overlook `db_locked: True` and output `"All metrics are normal."`
    2. **CPU Starvation:** Running `deepseek-r1:1.5b` with `num_predict=800` saturated the Intel i5 CPU for >60s, degrading `Fast Reflex` latency from `1.8s` to `17.4s`.
* **Fixes for Run 005:**
  1. Pre-filter active anomalies in `brain/fast_reflex.py` so the small model only evaluates active faults.
  2. Cap `Slow Thinker` to `num_predict=250` so background reasoning cannot starve the reflex thread on CPU.

---

## Run 005: Anomaly Pre-Filtering & Bounded CPU Reasoning (Stable Baseline)
* **Git Tag:** `v0.5-stable-loop`
* **Hardware / Runtime:** MacBook Pro (Intel Core i5) | Ollama (`qwen2.5:1.5b` + `deepseek-r1:1.5b`)
* **Observed Metrics:**
  * **Recovery Rate:** **100% (9/9 faults healed)** across `connection_leak`, `latency_spike`, `db_lock`, and `corrupt_cache` with zero cascading failures.
  * **Fast Reflex Latency:** `1,232ms – 4,150ms` (average ~2.2s on Intel i5 CPU).
  * **Guardrail Accuracy:** **100% precision** (0 false positives, 0 data corruption events).
  * **Escalation Efficiency:** 0 unnecessary wake-ups of `Slow Thinker`—preserving CPU headroom for continuous real-time control.

---

## Run 006: Affective State & Homeostatic Drives (`brain/affective_state.py`)
* **Git Tag:** `v0.6-affective-loop`
* **Hardware / Runtime:** MacBook Pro (Intel Core i5) | Ollama (`qwen2.5:1.5b` + `deepseek-r1:1.5b`)
* **Observed Metrics:**
  * **Recovery Rate:** **100% (5/5 faults healed)** on first reflex pass (`corrupt_cache`, `db_lock`, `connection_leak`).
  * **Affective Regulation:** `Anxiety` spiked to `0.30` on fault detection and decayed back to `0.00` post-recovery; `Frustration` and `Fatigue` remained at `0.00` with zero unnecessary `Slow Thinker` escalations.
  * **Fast Reflex Latency:** `1,256ms – 6,457ms` (steady ~1.7s average after initial cold start).
