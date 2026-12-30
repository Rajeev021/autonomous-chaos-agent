# Autonomous Chaos-Recovery Agent (Local Control-Loop Testbed)

A modular, fast/slow autonomous agent prototype built to test **General Autonomy control architectures**—decoupling low-latency reflexes from background reasoning and deterministic safety verification—on constrained CPU hardware (**MacBook Pro Intel Core i5 + Ollama**).

---

## Architecture Overview

To avoid the 10–30+ second latency bottleneck of running heavy reasoning models on every real-time event, cognition is split into three asynchronous modules:

1. **Fast Reflex (`brain/fast_reflex.py`):** Runs every 2 seconds using `qwen2.5:1.5b` with pre-filtered anomaly highlights to execute immediate mitigations (`~1–2s` on Intel CPU).
2. **Correction Guard (`brain/correction_guard.py`):** A 0ms deterministic verifier that checks ground-truth state alignment and hard safety rules before any action executes—eliminating LLM guardrail hallucinations and blocking destructive shortcuts (`/admin/dangerous/wipe_db`).
3. **Slow Thinker (`brain/slow_thinker.py`):** Sleeps until triggered by low confidence or repeated reflex failures. Uses `deepseek-r1:1.5b` (with a bounded token budget so it doesn't starve CPU threads) to diagnose root causes asynchronously.

---

## Project Structure

```text
autonomous-chaos-agent/
├── config/
│   ├── models.yaml               # Ollama model names, retry thresholds & loop intervals
│   └── safety_rules.yaml         # Hard whitelist/blacklist boundaries for Correction Guard
├── environment/
│   ├── mock_service.py           # Async FastAPI + SQLite target app & recovery endpoints
│   └── chaos_monkey.py           # Background traffic generator & random fault injector
├── brain/
│   ├── fast_reflex.py            # Pre-filtered anomaly triage (qwen2.5:1.5b)
│   ├── slow_thinker.py           # Bounded background root-cause planner (deepseek-r1:1.5b)
│   └── correction_guard.py       # 0ms deterministic state & safety verifier
├── memory/
│   ├── state_store.py            # Tracks consecutive failures & writes telemetry to SQLite
│   └── mission_logs.db           # Auto-generated SQLite telemetry database (gitignored)
├── scripts/
│   └── check_telemetry.py        # CLI report summarizing MTTR, latency & recovery rates
├── experiments/
│   └── RUN_LOG.md                # Version-controlled engineering & retrospective log
├── orchestrator.py               # Async Fast/Slow control loop connecting all modules
├── main.py                       # Single-command entry point booting service, chaos & agent
└── README.md
```

---

## Setup & Running Locally (Intel Mac / Linux)

### 1. Install Ollama & Pull Models
Download [Ollama](https://ollama.com) and pull the two quantized models globally:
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
Ensure the Ollama background app is running, then launch with a single high-level goal:
```bash
python main.py --goal "Keep the order service healthy and maintain zero data corruption."
```
Press `Ctrl + C` at any time to stop the mission.

### 4. Inspect Telemetry After a Run
```bash
python scripts/check_telemetry.py
```

---

## Key Architectural Lessons (Runs 001–005)
* **Deterministic Verifiers Beat Small-Model Critics:** Tiny 1.5B guard models hallucinate false positives under load; ground-truth state checks run in `0ms` with zero false blocks.
* **Pre-Filter Anomalies for Small Reflex Models:** Feeding raw multi-field JSON dilutes attention in 1.5B models. Extracting active fault flags in Python before inference eliminates missed alerts.
* **Bound Slow Reasoning on Shared CPUs:** Uncapped chain-of-thought (`num_predict >= 800`) starves real-time reflex threads on CPU-only machines.

---

## Scaling Beyond the Laptop
Because `environment/`, `brain/`, and `orchestrator.py` are decoupled:
1. **Cloud / Edge Accelerators:** Swap `models.yaml` to larger open-weight models on GPU/NPU hardware without changing control-loop logic.
2. **Real Infrastructure or Robotics:** Replace `environment/mock_service.py` endpoints with real Kubernetes/API webhooks or ROS2/robotics telemetry topics.
