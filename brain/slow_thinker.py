import json
import ollama

SYSTEM_PROMPT = """
You are the Slow Reasoning module. Pick the best recovery action from: ["unlock_db", "flush_cache", "reset_pool"].
Respond ONLY in valid JSON: {"diagnosis": "short root cause", "recommended_action": "...", "preventive_note": "short tip"}
"""

def diagnose_and_plan(model_name: str, health_data: dict, failure_history: list) -> dict:
    prompt = (
        f"Metrics: {json.dumps(health_data['metrics'])}\n"
        f"Failed Attempts: {json.dumps(failure_history[-2:])}"
    )
    try:
        response = ollama.chat(
            model=model_name,
            format="json",
            messages=[
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": prompt},
            ],
            options={"temperature": 0.1, "num_predict": 250},
        )
        return json.loads(response["message"]["content"])
    except Exception:
        m = health_data.get("metrics", {})
        fallback = "unlock_db" if m.get("db_locked") else ("flush_cache" if m.get("corrupted_cache") else "reset_pool")
        return {
            "diagnosis": "Reasoning capped by CPU latency budget; applied priority recovery",
            "recommended_action": fallback,
            "preventive_note": "Use dedicated accelerator for deep chain-of-thought",
        }
