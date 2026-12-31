# Autonomous Chaos-Recovery Agent (Local Intel CPU / Ollama Edition)

A modular, fast/slow autonomous agent testbed built to validate **General Autonomy** principles—specifically decoupling low-latency reflexes from heavy reasoning, enforcing deterministic pre-execution safety guardrails, and regulating loop urgency via **homeostatic drives (artificial emotions)** on constrained hardware (**Intel Core i5 MacBook Pro** without discrete GPUs).

## Architecture Overview

Cognition and self-regulation are split into four lightweight modules:

1. **Fast Reflex (`brain/fast_reflex.py`):** Pre-filters active anomalies and uses a tiny quantized model (`qwen2.5:1.5b`, `num_predict=45`) to execute rapid mitigations (`~1.2–2.2s` on Intel i5 CPU).
2. **Slow Thinker (`brain/slow_thinker.py`):** Sleeps until triggered by repeated reflex failures, low confidence, or high frustration. Uses a bounded reasoning model (`deepseek-r1:1.5b`, `num_predict=250`) in a parallel background thread without starving the reflex loop.
3. **Correction Guard (`brain/correction_guard.py`):** Runs in `0ms` before every action—enforcing YAML safety blacklists (blocking `/admin/dangerous/wipe_db`) and ground-truth state checks to prevent hallucinated blocks or no-op loops.
4. **Affective State (`brain/affective_state.py`):** Tracks internal homeostatic drives (`Anxiety`, `Frustration`, and `Fatigue`) to dynamically accelerate polling during outages (`0.5s`), ban repeated failing actions (`frustration pivot`), and throttle heavy reasoning when CPU latency spikes (`fatigue guard`).

## Project Structure

```text
autonomous-chaos-agent/
├── config/
│   ├── models.yaml               # Ollama model names, retry thresholds & loop intervals
│   └── safety_rules.yaml         # Hard whitelist/blacklist boundaries for Correction Guard
├── environment/
│   ├── mock_service.py           # Async FastAPI + SQLite target service (orders + chaos/recovery endpoints)
│   └── chaos_monkey.py           # Simulates customer orders & injects random faults every 15–25s
├── brain/
│   ├── fast_reflex.py            # Pre-filtered anomaly triage (qwen2.5:1.5b)
│   ├── slow_thinker.py           # Bounded root-cause diagnosis on-demand (deepseek-r1:1.5b)
│   ├── correction_guard.py       # 0ms deterministic safety & state verifier
│   └── affective_state.py        # Homeostatic drives (Anxiety, Frustration, Fatigue)
├── memory/
│   ├── state_store.py            # SQLite telemetry logger & consecutive failure tracker
│   └── mission_logs.db           # Auto-generated SQLite database of decisions & latencies
├── experiments/
│   └── RUN_LOG.md                # Versioned engineering log & metrics across Runs 001–006
├── scripts/
│   └── inspect_metrics.py        # CLI report summarizing MTTR, latencies & guardrail blocks
├── orchestrator.py               # Async Fast/Slow control loop connecting all modules
├── main.py                       # Single-command entry point booting service, chaos & agent
├── ROADMAP.md                    # Phased roadmap from v0.6 prototype to General Autonomy
├── PRODUCTION_GAPS.md            # Production hardening & distributed scaling checklist
└── README.md
```

## Quick Start (Intel Mac / CPU Setup)

### 1. Install Ollama & Pull Models
Install [Ollama for macOS](https://ollama.com) and pull the two lightweight models:
```bash
ollama pull qwen2.5:1.5b
ollama pull deepseek-r1:1.5b
```

### 2. Create Virtual Environment with `uv`
```bash
uv venv --python 3.12
source .venv/bin/activate
uv pip install fastapi uvicorn ollama pydantic pyyaml httpx
```

### 3. Run the Autonomous Benchmark
```bash
python main.py --goal "Keep the order service healthy and maintain zero data corruption."
```
Press `Ctrl + C` at any time to stop the mission.

### 4. Inspect Telemetry Metrics
```bash
python scripts/inspect_metrics.py
```

## Key Engineering Lessons (Runs 001–006)
* **Deterministic Guardrails > Small LLM Guards:** Replacing a 1.5B LLM verifier with `0ms` ground-truth state checks eliminated false-positive blocks and cut loop latency in half.
* **Pre-Filter Anomalies for Small Models:** Passing raw dictionaries of healthy + broken metrics caused `1.5B` attention dilution; extracting active anomalies first restored 100% fault detection.
* **Homeostatic Self-Regulation (`v0.6`):** Modeling `Anxiety`, `Frustration`, and `Fatigue` replaces rigid static thresholds with adaptive polling, automatic loop-breaking, and CPU thermal/latency protection.
* **Bound CPU Token Budgets:** Capping `deepseek-r1:1.5b` to `250` tokens prevented background reasoning from starving the reflex thread on an Intel Core i5 CPU.