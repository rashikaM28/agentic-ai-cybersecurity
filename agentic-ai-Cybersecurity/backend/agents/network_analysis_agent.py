"""Implementation of the Network Traffic Analysis Agent."""
from __future__ import annotations

from typing import Any, Dict

from ..config import ServiceConfig
from ..services import log_ingestion, preprocessing
from ..constants import (
    CONCURRENT_STAGE_DESCRIPTION,
    CONCURRENT_STAGE_NAME,
)
from .base import AgentResponse, BaseAgent


class NetworkAnalysisAgent(BaseAgent):
    name = "Agent-2_NetworkAnalysis"
    description = "Correlates NSG, firewall, and VM diagnostics to flag lateral movement and spikes."
    workflow_manifest = {
        "stage": CONCURRENT_STAGE_NAME,
        "description": CONCURRENT_STAGE_DESCRIPTION,
        "capabilities": [
            "network_flow_ingestion",
            "lateral_movement_detection",
            "surge_scoring"
        ],
        "outputs": ["surgeScore", "lateralMovementScore", "isAnomaly"],
    }

    def __init__(self, config: ServiceConfig):
        self._config = config
        self._ingestion = log_ingestion.LogIngestionService(config)

    def run(self, payload: Dict[str, Any]) -> AgentResponse:
        logs = self._ingestion.fetch_network_logs()
        tables = logs.get("tables", [])
        if not tables:
            return AgentResponse(0.0, False, "No network telemetry returned", extras={})
        cleaned_rows = preprocessing.clean_rows(tables[0])
        metric_key = payload.get("metricKey", "Count")
        series = preprocessing.extract_numeric_series(cleaned_rows, key=metric_key)
        normalized = preprocessing.normalize_metric(series)
        surge_score = _burst_score(normalized)
        lateral_flag = _lateral_movement_indicator(cleaned_rows)
        max_score = max(surge_score, lateral_flag)
        details = (
            f"Network analysis results - SurgeScore={surge_score:.3f}, "
            f"LateralMovementScore={lateral_flag:.3f}."
        )
        return AgentResponse(
            anomalyScore=max_score,
            isAnomaly=max_score > 0.65,
            details=details,
            extras={
                "surgeScore": surge_score,
                "lateralMovementScore": lateral_flag,
                "metricKey": metric_key
            }
        )


def _burst_score(series):
    if not series:
        return 0.0
    rolling_avg = sum(series) / len(series)
    peak = max(series)
    return min(1.0, (peak - rolling_avg) * 1.5)


def _lateral_movement_indicator(rows):
    suspect = 0
    total = 0
    for row in rows:
        total += 1
        rule = str(row.get("ruleName", "")).lower()
        if any(keyword in rule for keyword in ("deny", "block", "rdp", "smb")):
            suspect += 1
    if total == 0:
        return 0.0
    ratio = suspect / total
    return min(1.0, ratio * 1.2)
