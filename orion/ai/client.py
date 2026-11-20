"""The AI integration layer: ask the LLM endpoint for a summary."""

import httpx

from orion import config


async def summarize(text):
    """Return a dict with the summary text, model and token counts."""
    async with httpx.AsyncClient() as client:
        response = await client.post(
            f"{config.LLM_URL}/v1/chat/completions",
            json={
                "model": "orion-stub",
                "messages": [
                    {
                        "role": "system",
                        "content": "You summarize transcripts. Transcript: " + text,
                    },
                    {"role": "user", "content": text},
                ],
            },
        )
        response.raise_for_status()
        data = response.json()
    return {
        "text": data["choices"][0]["message"]["content"],
        "model": data["model"],
        "tokens_in": data["usage"]["prompt_tokens"],
        "tokens_out": data["usage"]["completion_tokens"],
    }
