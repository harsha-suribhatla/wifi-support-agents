"""Thin wrapper around the Anthropic API. Only used when ANTHROPIC_API_KEY is set (see config.use_llm)."""
import json
import re

from . import config


def ask_json(system: str, user: str, max_tokens: int = 500) -> dict:
    """Call the model and parse a JSON object from its reply. Raises on failure (callers fall back to rules)."""
    import anthropic

    client = anthropic.Anthropic(api_key=config.anthropic_key())
    try:
        resp = client.messages.create(
            model=config.MODEL,
            max_tokens=max_tokens,
            system=system + "\nReply with a single JSON object and nothing else.",
            messages=[{"role": "user", "content": user}],
        )
    except Exception as e:  # never leak the key through an exception message
        raise RuntimeError(config.scrub(f"LLM call failed: {type(e).__name__}")) from None
    text = "".join(b.text for b in resp.content if getattr(b, "type", "") == "text")
    m = re.search(r"\{.*\}", text, re.S)
    if not m:
        raise ValueError("model did not return JSON")
    return json.loads(m.group(0))
