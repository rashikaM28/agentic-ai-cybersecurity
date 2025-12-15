"""Implementation of the Translator Agent that can use MCP server.

Given a prompt and optional translation fields, this agent decides whether to
invoke the MCP translate path and returns a structured AgentResponse with
translation details.
"""
from __future__ import annotations

from typing import Any, Dict

from ..constants import (
    CONCURRENT_STAGE_DESCRIPTION,
    CONCURRENT_STAGE_NAME,
)
from .base import AgentResponse, BaseAgent
from ..mcp_client import mcp_call_by_prompt


class TranslatorAgent(BaseAgent):
    name = "Agent-3_Translator"
    description = "Translates content using the MCP server (Azure Translator)."
    workflow_manifest = {
        "stage": CONCURRENT_STAGE_NAME,
        "description": CONCURRENT_STAGE_DESCRIPTION,
        "capabilities": [
            "mcp_server_connection",
            "translation",
        ],
        "outputs": ["translation", "calledEndpoint"],
    }

    def __init__(self, config: Any | None = None):
        # TranslatorAgent currently does not require service configuration,
        # but accept it for parity with other agents and future expansion.
        self._config = config

    def run(self, payload: Dict[str, Any]) -> AgentResponse:
        prompt = payload.get("prompt", "")
        text = payload.get("text", "")
        to = payload.get("to", "")
        from_lang = payload.get("from_lang", "")

        # Let the MCP prompt router decide if translation or anomalies is intended
        result = mcp_call_by_prompt(prompt, text=text, to=to, from_lang=from_lang)

        # If it's not a translation intent, return a "no-op" style response
        if isinstance(result, dict) and "openapi" in result:
            return AgentResponse(
                anomalyScore=0.0,
                isAnomaly=False,
                details="TranslatorAgent: no translation intent detected; returned available methods.",
                extras={"methods": list((result.get("openapi", {}) or {}).get("paths", {}).keys())},
            )

        return AgentResponse(
            anomalyScore=0.0,
            isAnomaly=False,
            details="TranslatorAgent: translation or anomalies response returned.",
            extras={"result": result, "calledEndpoint": "auto"},
        )
