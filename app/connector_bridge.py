from dataclasses import dataclass, field
import os
from typing import Any, Callable, Dict, List, Optional

from app.agent_core import AgentCore, ToolSpec
from app.llm_client import LLMConfig, chat_completion


DEFAULT_GEMINI_OPENAI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/openai"


@dataclass
class ConnectorProfile:
    name: str
    kind: str  # "composio" | "mcp" | "openai-gateway" | "local-fallback"
    endpoint: Optional[str] = None
    enabled: bool = True
    metadata: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ConnectorBridge:
    agent: AgentCore = field(default_factory=AgentCore)
    connectors: Dict[str, ConnectorProfile] = field(default_factory=dict)

    def register_connector(
        self,
        profile: ConnectorProfile,
        handler: Callable[[Dict[str, Any]], Dict[str, Any]],
    ) -> None:
        self.connectors[profile.name] = profile
        self.agent.register_tool(
            ToolSpec(
                name=profile.name,
                description=f"{profile.kind} connector ({profile.endpoint or 'local'})",
                handler=handler,
            )
        )

    def resolve_llm_config(
        self,
        *,
        prefer_gemini_openai: bool = True,
        fallback_model: str = "gemini-2.5-flash",
    ) -> Optional[LLMConfig]:
        cfg = LLMConfig.from_env()
        if cfg is not None:
            return cfg

        api_key = os.environ.get("GEMINI_API_KEY", "").strip()
        if not api_key or not prefer_gemini_openai:
            return None

        base_url = os.environ.get(
            "GEMINI_OPENAI_BASE_URL", DEFAULT_GEMINI_OPENAI_BASE_URL
        ).rstrip("/")
        model = os.environ.get("LLM_MODEL", fallback_model).strip() or fallback_model
        return LLMConfig(
            api_key=api_key,
            base_url=base_url,
            model=model,
            timeout_seconds=30.0,
            max_retries=2,
        )

    def execute_connector(self, name: str, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        payload = payload or {}
        if name not in self.connectors:
            return {
                "ok": False,
                "connector": name,
                "error": "connector_not_registered",
            }
        profile = self.connectors[name]
        if not profile.enabled:
            return {
                "ok": False,
                "connector": name,
                "error": "connector_disabled",
            }
        record = self.agent.step(
            task=f"connector:{name}",
            tool_name=name,
            payload=payload,
        )
        return {
            "ok": record.get("status") == "executed",
            "connector": name,
            "kind": profile.kind,
            "record": record,
        }

    def ask_with_bridge(
        self,
        prompt: str,
        *,
        system_prompt: Optional[str] = None,
        connector_name: Optional[str] = None,
        connector_payload: Optional[Dict[str, Any]] = None,
    ) -> Dict[str, Any]:
        connector_result: Optional[Dict[str, Any]] = None
        if connector_name:
            connector_result = self.execute_connector(connector_name, connector_payload)

        cfg = self.resolve_llm_config()
        if cfg is None:
            return {
                "ok": False,
                "configured": False,
                "error": "No LLM_API_KEY or GEMINI_API_KEY configured",
                "connector_result": connector_result,
            }

        messages: List[Dict[str, str]] = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        if connector_result is not None:
            messages.append(
                {
                    "role": "system",
                    "content": f"Connector context ({connector_name}): {connector_result}",
                }
            )
        messages.append({"role": "user", "content": prompt})

        llm_result = chat_completion(messages, config=cfg)
        self.agent.history.append(
            {
                "task": prompt,
                "tool": "connector_bridge",
                "connector": connector_name,
                "status": "completed" if llm_result.get("ok") else "degraded",
                "model": cfg.model,
            }
        )
        return {
            "ok": bool(llm_result.get("ok")),
            "configured": True,
            "llm": llm_result,
            "connector_result": connector_result,
        }
