"""Base classes for Microsoft Agentic Framework compatible agents."""
from __future__ import annotations

from typing import Any, Dict, Protocol

from ..models import AgentResponse


class AgentResult(Protocol):
    anomalyScore: float
    isAnomaly: bool
    details: str

class BaseAgent:
    name: str
    description: str

    def run(self, payload: Dict[str, Any]) -> AgentResponse:
        raise NotImplementedError
