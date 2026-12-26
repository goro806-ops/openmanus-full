from dataclasses import dataclass
import json
import os
from typing import Any, Dict, List, Optional
from urllib import error, request


@dataclass
class LLMConfig:
    api_key: str
    base_url: str
    model: str
    timeout_seconds: float = 30.0
    max_retries: int = 2

    @classmethod
    def from_env(cls) -> Optional["LLMConfig"]:
        api_key = os.environ.get("LLM_API_KEY", "").strip()
        if not api_key:
            return None
        base_url = os.environ.get("LLM_BASE_URL", "https://api.openai.com/v1").rstrip("/")
        model = os.environ.get("LLM_MODEL", "gpt-4o-mini").strip() or "gpt-4o-mini"
        timeout_raw = os.environ.get("LLM_TIMEOUT_SECONDS", "30.0")
        retries_raw = os.environ.get("LLM_MAX_RETRIES", "2")
        try:
            timeout_seconds = max(1.0, float(timeout_raw))
        except ValueError:
            timeout_seconds = 30.0
        try:
            max_retries = max(0, min(5, int(retries_raw)))
        except ValueError:
            max_retries = 2
        return cls(
            api_key=api_key,
            base_url=base_url,
            model=model,
            timeout_seconds=timeout_seconds,
            max_retries=max_retries,
        )


def chat_completion(
    messages: List[Dict[str, str]],
    *,
    temperature: float = 0.2,
    max_tokens: int = 512,
    config: Optional[LLMConfig] = None,
) -> Dict[str, Any]:
    cfg = config or LLMConfig.from_env()
    if cfg is None:
        return {
            "ok": False,
            "configured": False,
            "error": "LLM_API_KEY is not configured",
        }

    url = f"{cfg.base_url}/chat/completions"
    payload = json.dumps(
        {
            "model": cfg.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens,
        }
    ).encode("utf-8")

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {cfg.api_key}",
    }

    last_error: Optional[str] = None
    for attempt in range(cfg.max_retries + 1):
        req = request.Request(url, data=payload, headers=headers, method="POST")
        try:
            with request.urlopen(req, timeout=cfg.timeout_seconds) as resp:
                body = json.loads(resp.read().decode("utf-8"))
                choices = body.get("choices") or []
                content = ""
                if choices:
                    msg = choices[0].get("message") or {}
                    content = msg.get("content") or ""
                return {
                    "ok": True,
                    "configured": True,
                    "model": body.get("model", cfg.model),
                    "content": content,
                    "attempt": attempt + 1,
                }
        except error.HTTPError as exc:
            last_error = f"HTTP {exc.code}"
            if exc.code < 500 and exc.code != 429:
                break
        except (error.URLError, TimeoutError, json.JSONDecodeError) as exc:
            last_error = exc.__class__.__name__

    return {
        "ok": False,
        "configured": True,
        "model": cfg.model,
        "error": last_error or "LLM request failed",
    }
