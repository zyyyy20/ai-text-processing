from collections.abc import AsyncIterator
import json

import httpx

from app.core.config import settings


class DeepSeekConfigError(RuntimeError):
    pass


async def stream_chat(messages: list[dict[str, str]]) -> AsyncIterator[str]:
    if not settings.deepseek_api_key:
        raise DeepSeekConfigError("DEEPSEEK_API_KEY is required for real model calls")

    payload = {
        "model": settings.deepseek_model,
        "messages": messages,
        "stream": True,
    }
    headers = {
        "Authorization": f"Bearer {settings.deepseek_api_key}",
        "Content-Type": "application/json",
    }
    timeout = httpx.Timeout(settings.task_timeout_seconds)
    url = f"{settings.deepseek_base_url.rstrip('/')}/chat/completions"

    async with httpx.AsyncClient(timeout=timeout) as client:
        async with client.stream("POST", url, json=payload, headers=headers) as response:
            response.raise_for_status()
            async for line in response.aiter_lines():
                if not line.startswith("data: "):
                    continue
                data = line.removeprefix("data: ").strip()
                if data == "[DONE]":
                    break
                chunk = _extract_delta(data)
                if chunk:
                    yield chunk


def _extract_delta(raw_json: str) -> str:
    data = json.loads(raw_json)
    choices = data.get("choices") or []
    if not choices:
        return ""
    delta = choices[0].get("delta") or {}
    return delta.get("content") or ""
