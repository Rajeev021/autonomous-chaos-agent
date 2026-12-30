import json
import ollama

SYSTEM_PROMPT = """
You are the Fast Reflex module. Pick ONE action based on priority:
1. If db_locked is true -> "unlock_db"
2. Else if corrupted_cache is true -> "flush_cache"
3. Else if active_connections >= 85 or latency_ms >= 500 -> "reset_pool"
4. Else -> "none"

Return ONLY valid JSON: {"action": "...", "confidence": 0.95, "reason": "under 10 words"}
"""

def evaluate_reflex(model_name: str, health_data: dict) -> dict:
    # Pass only metrics to keep prompt tiny and fast on CPU
    prompt = f"Metrics: {json.dumps(health_data['metrics'])}"
    response = ollama.chat(
        model=model_name,
        format="json",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": 0.0, "num_predict": 60},
    )
    try:
        return json.loads(response["message"]["content"])
    except json.JSONDecodeError:
        return {"action": "none", "confidence": 0.0, "reason": "JSON parse failure"}
