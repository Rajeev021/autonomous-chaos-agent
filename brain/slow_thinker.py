import json
import ollama

SYSTEM_PROMPT = """
You are the Slow Reasoning module diagnosing a multi-fault system outage.
Choose the single best immediate action from: ["unlock_db", "flush_cache", "reset_pool"].
Respond ONLY in valid JSON with keys: "diagnosis", "recommended_action", "preventive_note".
"""

def diagnose_and_plan(model_name: str, health_data: dict, failure_history: list) -> dict:
    prompt = (
        f"Metrics: {json.dumps(health_data['metrics'])}\n"
        f"Recent Logs: {json.dumps(health_data.get('recent_logs', [])[-5:])}\n"
        f"Failed Attempts: {json.dumps(failure_history)}"
    )
    response = ollama.chat(
        model=model_name,
        format="json",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": 0.1, "num_predict": 800},
    )
    try:
        return json.loads(response["message"]["content"])
    except json.JSONDecodeError:
        # Fallback heuristic if reasoning model exceeds token budget
        m = health_data.get("metrics", {})
        fallback = "unlock_db" if m.get("db_locked") else ("flush_cache" if m.get("corrupted_cache") else "reset_pool")
        return {
            "diagnosis": "Token budget exceeded during deep reasoning; using priority fallback",
            "recommended_action": fallback,
            "preventive_note": "Increase num_predict or reduce log context",
        }
