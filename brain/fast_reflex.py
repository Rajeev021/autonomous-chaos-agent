import json
import ollama

SYSTEM_PROMPT = """
You are the Fast Reflex module of an autonomous system.
Analyze the health metrics and choose ONE immediate action from:
- "none" (if status is healthy)
- "unlock_db" (if db_locked is true)
- "flush_cache" (if corrupted_cache is true)
- "reset_pool" (if latency_ms >= 500 or active_connections >= 85)

Respond strictly in valid JSON with keys: "action", "confidence" (0.0 to 1.0), and "reason".
"""

def evaluate_reflex(model_name: str, health_data: dict) -> dict:
    prompt = f"Current Health State:\n{json.dumps(health_data, indent=2)}"
    response = ollama.chat(
        model=model_name,
        format="json",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": 0.1, "num_predict": 100},
    )
    try:
        return json.loads(response["message"]["content"])
    except json.JSONDecodeError:
        return {"action": "none", "confidence": 0.0, "reason": "JSON parse failure"}
