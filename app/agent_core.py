from dataclasses import dataclass, field
import os
from typing import Any, Callable, Dict, List, Optional

from app.llm_client import LLMConfig, chat_completion


def has_llm_api_key() -> bool:
    return bool(os.environ.get("LLM_API_KEY", "").strip())


@dataclass
class ToolSpec:
    name: str
    description: str
    handler: Callable[[Dict[str, Any]], Dict[str, Any]]


@dataclass
class AgentCore:
    name: str = "OpenManus-Agent"
    tools: Dict[str, ToolSpec] = field(default_factory=dict)
    history: List[Dict[str, Any]] = field(default_factory=list)

    def register_tool(self, spec: ToolSpec) -> None:
        self.tools[spec.name] = spec

    def ask_llm(self, prompt: str, system_prompt: Optional[str] = None) -> Dict[str, Any]:
        cfg = LLMConfig.from_env()
        if cfg is None:
            return {
                "ok": False,
                "configured": False,
                "error": "LLM_API_KEY is not configured",
            }
        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})
        result = chat_completion(messages, config=cfg)
        record: Dict[str, Any] = {
            "task": prompt,
            "tool": "llm_client",
            "status": "completed" if result.get("ok") else "degraded",
            "llm_configured": True,
            "model": cfg.model,
        }
        if result.get("ok"):
            record["output"] = result.get("content", "")
        else:
            record["error"] = result.get("error", "unknown_error")
        self.history.append(record)
        return result

    def step(
        self,
        task: str,
        tool_name: Optional[str] = None,
        payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        payload = payload or {}
        record: Dict[str, Any] = {
            "task": task,
            "tool": tool_name,
            "status": "recorded",
            "llm_configured": has_llm_api_key(),
        }
        if tool_name and tool_name in self.tools:
            record["output"] = self.tools[tool_name].handler(payload)
            record["status"] = "executed"
        elif tool_name:
            record["status"] = "missing_tool"
        self.history.append(record)
        return record
