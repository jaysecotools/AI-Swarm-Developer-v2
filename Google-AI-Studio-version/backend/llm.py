"""
llm.py — Ollama + OpenAI wrapper with model discovery.

Priority: Ollama local (default). Set SWARM_PROVIDER=openai
and OPENAI_API_KEY to use OpenAI.
"""

import json
import os
import urllib.request
import urllib.error


def list_ollama_models() -> list[dict]:
    """Return the models the local Ollama instance has pulled."""
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/api/tags"
    try:
        with urllib.request.urlopen(url, timeout=5) as resp:
            data = json.loads(resp.read())
        models = []
        for m in data.get("models", []):
            models.append({
                "name": m.get("name"),
                "size": m.get("size", 0),
                "modified_at": m.get("modified_at", ""),
                "provider": "ollama",
            })
        return sorted(models, key=lambda x: x["name"])
    except Exception:
        return []


def complete(
    system: str,
    user: str,
    model: str | None = None,
    provider: str = "ollama",
    temperature: float = 0.2,
) -> str:
    if provider == "openai":
        return _openai(system, user, model, temperature)
    return _ollama(system, user, model, temperature)


def _ollama(system: str, user: str, model: str | None, temperature: float) -> str:
    model = model or os.environ.get("SWARM_MODEL", "qwen2.5-coder:7b")
    url = os.environ.get("OLLAMA_URL", "http://localhost:11434").rstrip("/") + "/api/chat"
    num_ctx = int(os.environ.get("OLLAMA_NUM_CTX", "16384"))
    body = {
        "model": model,
        "stream": False,
        "options": {"temperature": temperature, "num_ctx": num_ctx},
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    req = urllib.request.Request(
        url, data=json.dumps(body).encode(),
        headers={"Content-Type": "application/json"},
    )
    try:
        with urllib.request.urlopen(req, timeout=600) as resp:
            data = json.loads(resp.read())
        return data["message"]["content"]
    except urllib.error.HTTPError as e:
        raise RuntimeError(f"Ollama HTTP {e.code}: {e.read().decode(errors='replace')[:300]}")
    except urllib.error.URLError as e:
        raise RuntimeError(f"Ollama unreachable at {url}: {e}")


def _openai(system: str, user: str, model: str | None, temperature: float) -> str:
    api_key = os.environ.get("OPENAI_API_KEY")
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not set")
    model = model or os.environ.get("SWARM_MODEL", "gpt-4o-mini")
    body = {
        "model": model, "temperature": temperature,
        "messages": [
            {"role": "system", "content": system},
            {"role": "user", "content": user},
        ],
    }
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions",
        data=json.dumps(body).encode(),
        headers={
            "Content-Type": "application/json",
            "Authorization": f"Bearer {api_key}",
        },
    )
    with urllib.request.urlopen(req, timeout=180) as resp:
        data = json.loads(resp.read())
    return data["choices"][0]["message"]["content"]