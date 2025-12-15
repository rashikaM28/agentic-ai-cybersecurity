"""Response data structures shared across agents and APIs."""
from __future__ import annotations


from dataclasses import dataclass
from typing import Any, Dict, List
from pydantic import BaseModel

# Translation response models for MCP translation scenario
class Translation(BaseModel):
    text: str
    to: str

class TranslateResponse(BaseModel):
    translations: List[Translation]


@dataclass
class AgentResponse:
    anomalyScore: float
    isAnomaly: bool
    details: str
    extras: Dict[str, Any]

    def to_dict(self) -> Dict[str, Any]:
        return {
            "anomalyScore": self.anomalyScore,
            "isAnomaly": self.isAnomaly,
            "details": self.details,
            "extras": self.extras
        }
