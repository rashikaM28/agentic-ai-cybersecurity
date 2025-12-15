"""Pydantic request models shared across FastAPI endpoints."""
from __future__ import annotations

from datetime import datetime
from typing import List

from pydantic import BaseModel


class MetricPoint(BaseModel):
    """One sample in a time-series metric."""

    timestamp: datetime
    value: float


class MetricSeriesPayload(BaseModel):
    """Represents a named metric series (CPU, memory, network, etc.)."""

    name: str
    points: List[MetricPoint]
    granularity: str | None = None
    sensitivity: int | None = None


class AnomalyDetectionRequest(BaseModel):
    """Defines the JSON contract for anomaly-only POST requests."""

    #timestamp: str  # ISO-8601 timestamp used for contextual logging.
    #logEntry: str  # Arbitrary log payload snippet for traceability.
    #userId: str  # User identity driving the investigation.
    metricKey: str | None = None  # Optional override for metric extraction.
    series: List[MetricSeriesPayload] | None = None  # Optional Azure time-series payloads.


class NetworkAnalysisRequest(BaseModel):
    """Defines the JSON contract for network telemetry analysis requests."""

    timestamp: str  # Event timestamp forwarded from the caller.
    flowRecord: str  # Serialized NSG/firewall flow snippet for auditing.
    sourceIp: str | None = None  # Optional IP metadata to enrich outputs.
    destinationIp: str | None = None  # Optional destination IP metadata.
    metricKey: str | None = None  # Optional override for metric extraction.


# Deprecated: ConcurrentDetectionRequest (legacy concurrent wrapper) – removed


class TranslateRequest(BaseModel):
    """
    Request model for translation via MCP server.

    Usage:
        - Used as the request body for the /api/translate FastAPI endpoint in app.py.
        - Passed to mcp_translate() in mcp_client.py, which forwards the request to the MCP server's /mcp/translate endpoint.
        - The MCP server then calls Azure Translate API and returns the result.
    Fields:
        text: The text to translate.
        to: Target language code (e.g., 'fr' for French).
        from_lang: Optional source language code.
    """
    text: str
    to: str
    from_lang: str | None = None

# Deprecated: AgentPromptRequest (legacy prompt-dispatch schema) – removed


class TranslatorAgentRequest(BaseModel):
    """Payload for the TranslatorAgent in concurrent workflows.

    Includes the prompt and optional translation fields used by the MCP router.
    """
    prompt: str | None = None
    text: str | None = None
    to: str | None = None
    from_lang: str | None = None


# Deprecated: ConcurrentTripleRequest (legacy triple-agent wrapper) – removed


class PromptOnlyRequest(BaseModel):
    """Minimal prompt-driven request for end-to-end agentic workflow.

    Optional translator fields allow prompt-only translation when provided.
    """
    prompt: str
    text: str | None = None
    to: str | None = None
    from_lang: str | None = None
