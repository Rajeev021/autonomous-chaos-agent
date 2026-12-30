import json
import ollama

SYSTEM_PROMPT = """
You are the Fast Reflex module. Map the active fault to ONE action:
- "db_locked" -> "unlock_db"
- "corrupted_cache" -> "flush_cache"
- "high_connections" or "high_latency" -> "reset_pool"

Respond ONLY in JSON: {"action": "...", "confidence": 0.95, "reason": "short reason"}
"""

def evaluate_reflex(model_name: str, health_data: dict) -> dict:
    m = health_data["metrics"]
    active_faults = []
    if m.get("db_locked"):
        active_faults.append("db_locked")
    if m.get("corrupted_cache"):
        active_faults.append("corrupted_cache")
    if m.get("active_connections", 0) >= 85:
        active_faults.append("high_connections")
    if m.get("latency_ms", 0) >= 500:
        active_faults.append("high_latency")

    if not active_faults:
        return {"action": "none", "confidence": 1.0, "reason": "No active faults"}

    prompt = f"Active Faults: {json.dumps(active_faults)}"
    response = ollama.chat(
        model=model_name,
        format="json",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": 0.0, "num_predict": 45},
    )
    try:
        return json.loads(response["message"]["content"])
    except json.JSONDecodeError:
        return {"action": "none", "confidence": 0.0, "reason": "JSON parse failure"}
