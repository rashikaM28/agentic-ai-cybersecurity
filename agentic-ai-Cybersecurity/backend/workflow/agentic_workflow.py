"""Concurrent Agentic Workflow Module

Implements:
- LLMReasoner: interprets prompt, fetches MCP methods, decides actions
- Dispatcher: triggers agents concurrently
- Agents: AnomaliesAgent, NetworkAnalyzerAgent, TranslatorAgent (wrappers)
- Aggregator: collects agent outputs into a unified response

Example Usage:
    from backend.agentic_workflow import (
        LLMReasoner, Dispatcher, Aggregator,
        AnomaliesAgent, NetworkAnalyzerAgent, TranslatorAgent,
    )
    from backend.config import DEFAULT_CONFIG

    # Initialize agents
    anomalies = AnomaliesAgent(DEFAULT_CONFIG)
    network = NetworkAnalyzerAgent(DEFAULT_CONFIG)
    translator = TranslatorAgent(DEFAULT_CONFIG)

    # Reason over a single prompt
    reasoner = LLMReasoner()
    decision = reasoner.decide(
        prompt="translate 'Hello world' to French and check network",
    )

    # Dispatch concurrently
    dispatcher = Dispatcher(anomalies, network, translator)
    results = dispatcher.run_concurrent(
        prompt=decision["prompt"],
        mcp_paths=decision["mcp"]["paths"],
        intent=decision["intent"],
    )

    # Aggregate
    unified = Aggregator(
        prompt=decision["prompt"],
        mcp=decision["mcp"],
        intent=decision["intent"],
        results=results,
    )
    print(unified)
"""

from __future__ import annotations

import asyncio
from typing import Any, Dict, Optional, List
from datetime import datetime, timezone

from backend.mcp_client import mcp_list_methods
from backend.agents.anomaly_detection_agent import AnomalyDetectionAgent
from backend.agents.network_analysis_agent import NetworkAnalysisAgent
from backend.agents.translator_agent import TranslatorAgent as _TranslatorAgent
from backend.models import TranslatorAgentRequest


def _infer_prompt_intent(prompt: str) -> str:
    text = prompt.lower()
    both_keywords = (
        "both", "all agents", "dual", "concurrent",
        "execute both", "run both", "full workflow", "network and anomaly",
    )
    anomaly_keywords = ("anomaly", "drift", "behavior", "anomalies", "anomalous")
    network_keywords = ("network", "traffic", "nsg", "flow", "lateral", "firewall")
    if any(k in text for k in both_keywords):
        return "both"
    if any(k in text for k in anomaly_keywords) and not any(k in text for k in network_keywords):
        return "anomaly"
    if any(k in text for k in network_keywords) and not any(k in text for k in anomaly_keywords):
        return "network"
    return "both"


class LLMReasoner:
    """Interprets prompt, retrieves MCP method list, decides intent and target function(s)."""

    def decide(self, prompt: str) -> Dict[str, Any]:
        spec = mcp_list_methods()
        paths = list((spec.get("paths", {}) or {}).keys())
        intent = _infer_prompt_intent(prompt)
        return {
            "prompt": prompt,
            "intent": intent,
            "mcp": {"paths": paths, "raw": spec},
        }


class AnomaliesAgent:
    def __init__(self, config: Any):
        self._agent = AnomalyDetectionAgent(config)

    async def run(self, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # If no payload provided, invoke default log-based detection path
        use_payload = payload or {}
        return self._agent.run(use_payload).to_dict()


class NetworkAnalyzerAgent:
    def __init__(self, config: Any):
        self._agent = NetworkAnalysisAgent(config)

    async def run(self, payload: Optional[Dict[str, Any]] = None) -> Dict[str, Any]:
        # If no payload provided, allow agent to use its defaults
        use_payload = payload or {}
        return self._agent.run(use_payload).to_dict()


class TranslatorAgent:
    def __init__(self, config: Any):
        self._agent = _TranslatorAgent(config)

    async def run(self, prompt: str, text: Optional[str] = None, to: Optional[str] = None, from_lang: Optional[str] = None) -> Dict[str, Any]:
        # Build translator request from prompt-only fields using existing dispatcher NLP
        request = TranslatorAgentRequest(prompt=prompt, text=text, to=to, from_lang=from_lang)
        return self._agent.run(request.dict()).to_dict()


class Dispatcher:
    """Runs agents concurrently based on intent; returns per-agent results."""

    def __init__(self, anomalies: AnomaliesAgent, network: NetworkAnalyzerAgent, translator: TranslatorAgent):
        self.anomalies = anomalies
        self.network = network
        self.translator = translator

    async def run_concurrent(self, prompt: str, mcp_paths: Any, intent: str,
                              anomaly_payload: Optional[Dict[str, Any]] = None,
                              network_payload: Optional[Dict[str, Any]] = None,
                              translator_text: Optional[str] = None,
                              translator_to: Optional[str] = None,
                              translator_from: Optional[str] = None) -> Dict[str, Any]:
        agent_statuses: List[Dict[str, Any]] = []

        def _stamp():
            now = datetime.now(timezone.utc)
            iso = now.isoformat().replace("+00:00", "Z")
            display = now.strftime("%A, %Y-%m-%d %H:%M:%S UTC")
            day_name = now.strftime("%A")
            return iso, display, day_name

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
            })
            return name, result

        tasks = [
            timed("translator", self.translator.run(prompt, translator_text, translator_to, translator_from)),
        ]
        # Include others if intent suggests; otherwise skip with placeholders handled inside
        if intent in ("anomaly", "both"):
            tasks.append(timed("anomaly", self.anomalies.run(anomaly_payload)))
        if intent in ("network", "both"):
            tasks.append(timed("network", self.network.run(network_payload)))
        results = await asyncio.gather(*tasks, return_exceptions=False)
        # Map results to names using returned (name, value) tuples
        out: Dict[str, Any] = {}
        for name, value in results:
            # Enrich agent response with SDK/engine details
            if isinstance(value, dict):
                extras = value.get("extras") if isinstance(value.get("extras"), dict) else {}
                extras["sdk"] = {"engine": "asyncio-dispatcher", "enabled": True}
                value["extras"] = extras
            out[name] = value
        # Fill skipped agents if excluded by intent
        if "anomaly" not in out:
            out["anomaly"] = {"status": "skipped", "reason": "intent excluded"}
        if "network" not in out:
            out["network"] = {"status": "skipped", "reason": "intent excluded"}
        return {"results": out, "agentStatuses": agent_statuses}


def Aggregator(prompt: str, mcp: Dict[str, Any], intent: str, results: Dict[str, Any]) -> Dict[str, Any]:
    return {
        "prompt": prompt,
        "intent": intent,
        "mcp": {"paths": mcp.get("paths", [])},
        "results": results,
    }
