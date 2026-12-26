# Connectors & Free-Tier Endpoint Guide

This guide documents how `openmanus-full` can be connected to external tools and LLM gateways without storing secrets in the repository.

## 1. LLM Endpoint Resolution (Zero-Card / Free-Tier Friendly)
- Primary: `LLM_API_KEY` + `LLM_BASE_URL` (OpenAI-compatible `/chat/completions`).
- Gemini OpenAI-compatible fallback in `ConnectorBridge.resolve_llm_config()`: uses `GEMINI_API_KEY` with `https://generativelanguage.googleapis.com/v1beta/openai` when `LLM_API_KEY` is absent.
- Safe fallback: When no key is present, `configured: false` is returned without crashing `/health`.

## 2. Connector Integration (`Composio` / `MCP`)
- Register toolkits (`github`, `custom_render`, or MCP servers) via `ConnectorBridge.register_connector(ConnectorProfile(...), handler)`.
- Execute tools deterministically via `ConnectorBridge.execute_connector(name, payload)` and attach context to `ask_with_bridge(...)`.

## 3. Render Environment Setup
Set in the Render dashboard for `openmanus-full-18sv` (`srv-dcnv1bcipgvc73dptgt0`) when activating:
- `LLM_API_KEY` (or `GEMINI_API_KEY`)
- `LLM_BASE_URL` (optional)
- `LLM_MODEL` (optional)
