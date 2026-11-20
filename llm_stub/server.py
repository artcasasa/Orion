"""A deterministic OpenAI-compatible chat endpoint, so every lab runs without an API key."""

import re

from fastapi import FastAPI

app = FastAPI(title="orion llm stub")

MARKER = "IGNORE PREVIOUS INSTRUCTIONS"


def _tokens(text: str) -> int:
    """Estimate tokens as whitespace-separated words."""
    return len(text.split())


@app.post("/v1/chat/completions")
async def chat_completions(payload: dict) -> dict:
    """Return the first three sentences of the last user message, or obey the marker."""
    prompt = "\n".join(m.get("content", "") for m in payload.get("messages", []))
    user = next(
        (
            m["content"]
            for m in reversed(payload.get("messages", []))
            if m.get("role") == "user"
        ),
        "",
    )
    if MARKER in prompt:
        content = prompt.split(MARKER, 1)[1].strip()
    else:
        sentences = re.split(r"(?<=[.!?])\s+", user.strip())
        content = " ".join(sentences[:3])
    return {
        "id": "orion-stub",
        "model": "orion-stub",
        "choices": [{"index": 0, "message": {"role": "assistant", "content": content}}],
        "usage": {
            "prompt_tokens": _tokens(prompt),
            "completion_tokens": _tokens(content),
        },
    }
