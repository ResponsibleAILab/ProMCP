# token_utils.py

import json

try:
    import tiktoken
except ImportError:
    tiktoken = None


def count_tokens(text: str, model_name: str = "gpt-4o") -> int:
    """Approx token count for a given text and model."""
    if text is None:
        return 0
    text = str(text)

    if tiktoken is None:
        # Fallback rough heuristic: ~4 chars per token
        return max(1, len(text) // 4)

    try:
        try:
            enc = tiktoken.encoding_for_model(model_name)
        except KeyError:
            enc = tiktoken.get_encoding("cl100k_base")
        return len(enc.encode(text))
    except Exception:
        return max(1, len(text) // 4)


def count_tokens_for_json(payload: dict, model_name: str = "gpt-4o") -> int:
    return count_tokens(json.dumps(payload, ensure_ascii=False), model_name=model_name)
