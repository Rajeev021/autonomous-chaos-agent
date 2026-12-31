# Roadmap to General Autonomy: From Local Prototype (`v0.6`) to Real-World Agency

This roadmap outlines the staged engineering milestones required to evolve the current **Autonomous Chaos-Recovery Agent (`v0.6-affective-loop`)** into a **General Autonomous System** capable of operating independently in open-ended, unpredictable physical and digital environments.

---

## Current Baseline: `v0.6-affective-loop` (Level 2–3 Narrow Autonomy)
* **What works:** Asynchronous Fast/Slow cognitive decoupling, `0ms` deterministic safety verification, anomaly pre-filtering, homeostatic drives (`Anxiety`, `Frustration`, `Fatigue`), and 100% first-pass recovery across 4 discrete fault modes on Intel Core i5 CPU hardware.
* **Current Limitations:** Fixed action space (3 hardcoded endpoints), stateless across restarts, clean JSON telemetry, and heuristic homeostatic equations rather than world-model surprise.

---

## Phase 1: Compound Reasoning & Multi-Step Planning (`v0.7 – v0.8`)
**Goal:** Move from single-step reflex fixes to ordered multi-step recovery plans when cascading or novel faults occur.
* **Multi-Fault Chaos Injection:** Update `environment/chaos_monkey.py` to inject 2–3 simultaneous faults (e.g., `db_lock` + `corrupt_cache` + `connection_leak`) and novel, unmapped error codes to stress-test `Frustration` pivots and `Slow Thinker` escalation.
* **Ordered Action Sequences (`slow_thinker.py`):** Upgrade the Slow Thinker to output dependency-aware plans (e.g., `["unlock_db", "flush_cache", "reset_pool"]`) rather than a single action.
* **Plan Execution & Rollback (`orchestrator.py`):** Execute multi-step plans sequentially, verifying system state after each step and rolling back if a step worsens health metrics.
* **Hardware Target:** Still runnable locally on Intel Core i5 / Ollama.

---

## Phase 2: Episodic Memory & Self-Improving Loops (`v0.9`)
**Goal:** Eliminate repeated mistakes over multi-day runs without manual prompt rewrites.
* **Episodic Vector/SQLite Retrieval (`memory/`):** Before `fast_reflex.py` or `slow_thinker.py` makes a decision, query `mission_logs.db` for past incidents with matching signatures and outcomes (*"Last time latency spiked with error X, `reset_pool` failed; `flush_cache` succeeded"*).
* **Automated Post-Mortem Distillation:** Periodically run an offline reflection job that summarizes successful Slow Thinker recoveries into new, compact few-shot rules for `fast_reflex.py`—progressively shrinking reliance on slow reasoning over time.
* **Hardware Target:** Local CPU or single cloud GPU (`vLLM` / `Ollama`).

---

## Phase 3: Open-Ended Action Synthesis & Sandboxed Verification (`v1.0`)
**Goal:** Break free from hardcoded recovery endpoints so the agent can solve problems nobody pre-programmed.
* **Dynamic Tool & Code Generation (MCP / CLI):** Instead of choosing from a fixed list of `/admin/recover/*` routes, give the Slow Thinker a sandboxed shell/Python interpreter or MCP tool registry to discover tools and write custom repair scripts at runtime.
* **Digital Twin Dry-Runs & Curiosity Exploration:** Upgrade `correction_guard.py` to a **state-forked sandbox** that tests AI-written fixes against a shadow snapshot before touching live state, while adding a `Curiosity` drive that safely probes unknown endpoints during calm periods.
* **Hardware Target:** Cloud GPU node (`32B–70B` reasoning models) or distilled local coding models.

---

## Phase 4: Embodied Physics & Reinforcement Learning (`v2.0` — The "Deep-Sea Robot" Stage)
**Goal:** Bridge the Sim-to-Real gap for continuous physical environments with noisy sensors and real-time control constraints.
* **Continuous Physics Simulation:** Swap `environment/` with a **Gymnasium / MuJoCo / Isaac Lab** 3D underwater or robotic control environment featuring continuous thruster physics, sonar noise, and unpredictable ocean currents.
* **Predictive World-Model Fear:** Upgrade `AffectiveState` from simple error counters to **world-model prediction surprise**—triggering defensive reflexes the instant physical sensor drift diverges from expected physics, even on unseen hazards.
* **RL Policy Distillation:** Train a continuous Reinforcement Learning policy (PPO / SAC) in simulation for millisecond motor stabilization (`20–100 Hz`), guided by high-level waypoints set asynchronously by your Slow Thinker (Vision-Language-Action model).

---

## Phase 5: Ultra-Low-Power Edge Silicon & Untethered Deployment (`v3.0` — General Autonomy)
**Goal:** Remove external power cables and cloud dependencies so the system survives for weeks on battery power.
* **Neuromorphic / Event-Driven Reflexes:** Convert the fast reflex policy into a **Spiking Neural Network (SNN)** running on event-driven silicon (e.g., Intel Loihi, BrainChip Akida, or custom FPGA) consuming `< 1 Watt`.
* **Quantized Edge NPU & Battery Homeostasis:** Deploy `1-bit` / `4-bit` quantized reasoning models on dedicated Edge NPUs (`5–15 Watts`) governed by real hardware battery and thermal `Fatigue` signals.
* **Formal Safety Verification:** Replace heuristic checks in `correction_guard.py` with **Control Barrier Functions (CBFs)** and formal mathematical invariants that guarantee physical and data safety under all operating conditions.

---

## Progress Tracker

| Milestone | Autonomy Level | Core Breakthrough | Target Environment |
| :--- | :--- | :--- | :--- |
| **`v0.5`** | Level 2–3 (Narrow) | Async Fast/Slow loop + 0ms deterministic guard | Local FastAPI + Intel i5 CPU |
| **`v0.6` (Current)** | Level 2–3+ (Self-Regulating) | Homeostatic drives (`Anxiety`, `Frustration`, `Fatigue`) | Local FastAPI + Intel i5 CPU |
| **`v0.8` (Phase 1)** | Level 3 (Conditional) | Multi-step cascading fault planning & rollback | Multi-fault Chaos Sandbox |
| **`v0.9` (Phase 2)** | Level 3+ (Adaptive) | Episodic memory & automated prompt distillation | 24-hour continuous endurance test |
| **`v1.0` (Phase 3)** | Level 4 (Digital) | Open-ended tool discovery, code synthesis & sandbox dry-runs | Cloud GPU + Dockerized Microservices |
| **`v2.0` (Phase 4)** | Level 4 (Embodied) | RL continuous control + World-Model predictive fear | MuJoCo / Gymnasium Physics Sim |
| **`v3.0` (Phase 5)** | Level 5 (General) | Neuromorphic/Edge NPU deployment + formal safety | Untethered Physical Robotics |
