import re
import json
import ollama

SYSTEM_PROMPT = """
You are the Slow Reasoning module. The Fast Reflex module failed to stabilize the system.
Analyze the full metrics, recent logs, and past failed attempts.
Formulate a recovery plan choosing from: ["unlock_db", "flush_cache", "reset_pool"].

After your reasoning, output a final JSON block wrapped in ```json ... ``` with keys:
"diagnosis", "recommended_action", and "preventive_note".
"""

def diagnose_and_plan(model_name: str, health_data: dict, failure_history: list) -> dict:
    prompt = (
        f"System Metrics & Logs:\n{json.dumps(health_data, indent=2)}\n\n"
        f"Recent Failed Attempts:\n{json.dumps(failure_history, indent=2)}"
    )
    response = ollama.chat(
        model=model_name,
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt},
        ],
        options={"temperature": 0.2, "num_predict": 500},
    )
    raw_text = response["message"]["content"]

    # Extract JSON block after DeepSeek's <think> reasoning
    match = re.search(r"```json\s*(\{.*?\})\s*```", raw_text, re.DOTALL)
    if match:
        try:
            return json.loads(match.group(1))
        except json.JSONDecodeError:
            pass

    return {
        "diagnosis": "Unable to parse structured plan",
        "recommended_action": "reset_pool",
        "preventive_note": raw_text[-150:],
    }
