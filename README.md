# Autonomous Chaos-Recovery Agent (Apple Silicon / MLX)

A modular, fast/slow autonomous agent testbed built for **MacBook M1**. It validates **General Autonomy** concepts—specifically decoupling low-latency reflexes from heavy reasoning and pre-execution safety verification—using local open-weight models without requiring discrete GPUs.

## Architecture Overview

Instead of running a single slow model sequentially on every event (10–30s latency), this system splits cognition into three asynchronous modules:

1. **Fast Reflex (`brain/fast_reflex.py`):** Runs every 1–2 seconds using a tiny quantized model (`1.5B–3B`) to triage metrics and execute immediate, low-latency mitigations (`< 200ms`).
2. **Slow Thinker (`brain/slow_thinker.py`):** Sleeps until triggered by an unknown failure or repeated reflex failure. Uses a `7B` reasoning model to analyze logs and formulate multi-step recovery plans.
3. **Correction Guard (`brain/correction_guard.py`):** Intercepts *all* actions from both models before execution to enforce safety rules, schema validity, and retry limits.

## Project Structure

```text
autonomous-chaos-agent/
├── config/
│   ├── models.yaml               # MLX model IDs, quantization settings & token limits
│   └── safety_rules.yaml         # Hard boundaries & forbidden commands for the verifier
├── environment/
│   ├── mock_service.py           # FastAPI + SQLite target service (simulates orders)
│   └── chaos_monkey.py           # Injects random latency, corrupted payloads & DB locks
├── brain/
│   ├── fast_reflex.py            # <200ms loop for instant triage & basic actions
│   ├── slow_thinker.py           # On-demand heavy reasoning for root-cause planning
│   └── correction_guard.py       # Pre-execution verifier & safety guardrail
├── memory/
│   ├── state_store.py            # Tracks mission state, past failures & retry counters
│   └── mission_logs.db           # Auto-generated SQLite log of actions & latencies
├── orchestrator.py               # Async Fast/Slow event loop connecting all modules
├── main.py                       # Entry point accepting the high-level mission goal
└── requirements.txt              # Project dependencies
```

## Setup on MacBook M1

### 1. Create a Virtual Environment
```bash
python3 -m venv .venv
source .venv/bin/activate
```

### 2. Install Dependencies
Add the following to `requirements.txt` and install:
```bash
cat << 'EOF' > requirements.txt
fastapi
uvicorn
mlx-lm
pydantic
pyyaml
httpx
EOF

pip install -r requirements.txt
```

### 3. Pre-Download Quantized MLX Models
Choose the tier matching your M1 unified memory so models stay in RAM without swapping:

* **For 8GB M1:**
  * Reflex/Guard: `mlx-community/Qwen2.5-1.5B-Instruct-4bit`
  * Slow Thinker: `mlx-community/DeepSeek-R1-Distill-Qwen-7B-4bit`
* **For 16GB+ M1:**
  * Reflex/Guard: `mlx-community/Qwen2.5-3B-Instruct-4bit`
  * Slow Thinker: `mlx-community/Qwen2.5-Coder-7B-Instruct-4bit`

## Running the Autonomy Benchmark

Launch the system with a single high-level instruction:

```bash
python main.py --goal "Keep the order service healthy and maintain zero data corruption."
```

### Key Metrics Logged (`memory/mission_logs.db`)
* **Mean Time to Recovery (MTTR):** How fast the fast/slow loop restores service health after a chaos injection.
* **Escalation Ratio:** Percentage of incidents resolved by `fast_reflex` vs. waking `slow_thinker`.
* **Guardrail Blocks:** Number of unsafe or looping actions caught by `correction_guard`.
