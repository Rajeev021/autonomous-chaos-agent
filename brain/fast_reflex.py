import json
import ollama

SYSTEM_PROMPT = """
You are the Fast Reflex triage module. Analyze the metrics and pick ONE action:
- "unlock_db": when db_locked is true
- "flush_cache": when corrupted_cache is true
- "reset_pool": when active_connections is 85 or higher (e.g., 98) OR latency_ms is 500 or higher (e.g., 2229)
- "none": ONLY when all metrics are normal

Example output:
{"action": "reset_pool", "confidence": 0.95, "reason": "Active connections at 98 near max limit"}

Return ONLY valid JSON.
"""

def evaluate_reflex(model_name: str, health_data: dict) -> dict:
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
