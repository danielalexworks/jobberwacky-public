# utils.py

import json
import re

def clean_llm_json_response(raw: str) -> dict:
    cleaned = raw.strip()

    # Remove markdown fences
    if cleaned.startswith("```json"):
        cleaned = cleaned[len("```json"):].strip()
    elif cleaned.startswith("```"):
        cleaned = cleaned[len("```"):].strip()
    if cleaned.endswith("```"):
        cleaned = cleaned[:-3].strip()

    # Remove any text before the first `{` and after the last `}`
    start = cleaned.find("{")
    end = cleaned.rfind("}")
    if start != -1 and end != -1:
        cleaned = cleaned[start:end+1]

    # Try to parse
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        print("❌ Failed to parse JSON. Cleaned string:\n", cleaned)
        print("Error details:", e)
        raise

def forgiving_llm_json_response(raw):
    cleaned = raw.strip().strip("```json").strip("```")
    cleaned = re.sub(r'[\x00-\x1f\x7f]', '', cleaned)  # strip control characters
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError as e:
        print("⚠️ JSON Decode Failed:", e)
        return {"error": "Failed to parse JSON", "raw": cleaned}

def replace_em_dashes_in_obj(obj):
    if isinstance(obj, dict):
        return {k: replace_em_dashes_in_obj(v) for k, v in obj.items()}
    elif isinstance(obj, list):
        return [replace_em_dashes_in_obj(elem) for elem in obj]
    elif isinstance(obj, str):
        return obj.replace("—", ", ")
    else:
        return obj