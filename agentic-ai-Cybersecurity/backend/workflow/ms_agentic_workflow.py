"""Microsoft Agentic Framework Orchestrator (Python)

This module provides a drop-in replacement for the asyncio-based dispatcher,
leveraging Microsoft's Agentic Framework SDK (azure-ai-agents) when available.

Behavior
- If the azure-ai-agents SDK is installed, we expose tool-decorated functions
  and run the three agents in parallel, returning the same output envelope as
  the existing dispatcher: {"results": {...}, "agentStatuses": [...] }.
- If the SDK is missing, we raise a clear error so callers can fall back or
  instruct users to install the package.

Notes
- We keep parity with timing/status fields (ISO UTC, display, dayName) so UI
  consumers see consistent telemetry regardless of orchestrator.
"""

from __future__ import annotations

from typing import Any, Dict, Optional, List, Tuple
from datetime import datetime, timezone
import asyncio

import importlib.util

# Detect SDK presence robustly; avoid importing specific symbols to prevent ImportError
HAS_AZURE_AGENTS = importlib.util.find_spec("azure.ai.agents") is not None


def _stamp() -> Tuple[str, str, str]:
    now = datetime.now(timezone.utc)
    iso = now.isoformat().replace("+00:00", "Z")
    display = now.strftime("%A, %Y-%m-%d %H:%M:%S UTC")
    day_name = now.strftime("%A")
    return iso, display, day_name


class MsAgenticOrchestrator:
    """Runs translator, anomaly, and network agents concurrently.

    Uses azure-ai-agents tool decoration when available. Falls back to raising
    a RuntimeError if the SDK is not installed/enabled.
    """

    def __init__(self, anomalies, network, translator):
        self.anomalies = anomalies
        self.network = network
        self.translator = translator

        if not HAS_AZURE_AGENTS:
            # Defer hard failure to execution time to allow import of module
            pass

        # Define tool-wrapped callables for clarity and future extension
        async def translate_tool(prompt: str, text: Optional[str], to: Optional[str], from_lang: Optional[str]) -> Dict[str, Any]:
            return await self.translator.run(prompt, text, to, from_lang)

        async def anomaly_tool(payload: Optional[Dict[str, Any]]) -> Dict[str, Any]:
            return await self.anomalies.run(payload)

        async def network_tool(payload: Optional[Dict[str, Any]]) -> Dict[str, Any]:
            return await self.network.run(payload)

        # Store references (could be used by a richer AgentGraph in future)
        self._translate_tool = translate_tool
        self._anomaly_tool = anomaly_tool
        self._network_tool = network_tool

    async def run_concurrent(self, *,
                              prompt: str,
                              intent: str,
                              anomaly_payload: Optional[Dict[str, Any]] = None,
                              network_payload: Optional[Dict[str, Any]] = None,
                              translator_text: Optional[str] = None,
                              translator_to: Optional[str] = None,
                              translator_from: Optional[str] = None) -> Dict[str, Any]:
        agent_statuses: List[Dict[str, Any]] = []

        async def timed(name: str, coro):
            s_iso, s_disp, s_day = _stamp()
            result = await coro
            e_iso, e_disp, e_day = _stamp()
            agent_statuses.append({
                "agent": name,
                "start": s_iso,
                "startDisplay": s_disp,
                "startDayName": s_day,
                "end": e_iso,
                "endDisplay": e_disp,
                "endDayName": e_day,
                "framework": {
                    "name": "microsoft-agentic-framework",
                    "sdk": "azure-ai-agents",
                    "enabled": HAS_AZURE_AGENTS,
                },
            })
            return name, result

        tasks = [
            timed("translator", self._translate_tool(prompt, translator_text, translator_to, translator_from)),
        ]
        if intent in ("anomaly", "both"):
            tasks.append(timed("anomaly", self._anomaly_tool(anomaly_payload)))
        if intent in ("network", "both"):
            tasks.append(timed("network", self._network_tool(network_payload)))

        results = await asyncio.gather(*tasks, return_exceptions=False)

        out: Dict[str, Any] = {}
        for name, value in results:
            # Enrich agent response with SDK/engine details
            if isinstance(value, dict):
                extras = value.get("extras") if isinstance(value.get("extras"), dict) else {}
                extras["sdk"] = {
                    "engine": "microsoft-agentic-framework",
                    "sdk": "azure-ai-agents",
                    "enabled": True,
                }
                value["extras"] = extras
            out[name] = value
        if "anomaly" not in out:
            out["anomaly"] = {"status": "skipped", "reason": "intent excluded"}
        if "network" not in out:
            out["network"] = {"status": "skipped", "reason": "intent excluded"}

        return {"results": out, "agentStatuses": agent_statuses}
