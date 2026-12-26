from dataclasses import dataclass, field
import os
from typing import Any, Callable, Dict, List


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

    def step(self, task: str, tool_name: str | None = None, payload: Dict[str, Any] | None = None) -> Dict[str, Any]:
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
