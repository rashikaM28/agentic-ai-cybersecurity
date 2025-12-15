"""Implementation of the Anomaly Detection Agent."""
from __future__ import annotations

from typing import Any, Dict, List, Optional

from ..config import ServiceConfig
from ..services import (
    anomaly_algorithms,
    log_ingestion,
    preprocessing
)
from ..services.azure_anomaly_detector import AzureAnomalyDetectorService
from ..constants import (
    CONCURRENT_STAGE_DESCRIPTION,
    CONCURRENT_STAGE_NAME,
)
from .base import AgentResponse, BaseAgent


class AnomalyDetectionAgent(BaseAgent):
    name = "Agent-1_AnomalyDetection"
    description = "Detects anomalous signals across Azure workloads via MCP pipelines."
    workflow_manifest = {
        "stage": CONCURRENT_STAGE_NAME,
        "description": CONCURRENT_STAGE_DESCRIPTION,
        "capabilities": [
            "mcp_server_connection",
            "azure_log_ingestion",
            "anomaly_detection"
        ],
        "outputs": ["anomalyScore", "isAnomaly", "isoScores", "statFlags", "automlScores"],
    }

    def __init__(self, config: ServiceConfig):
        self._config = config
        self._ingestion = log_ingestion.LogIngestionService(config)
        self._azure_detector: Optional[AzureAnomalyDetectorService] = None
        try:
            self._azure_detector = AzureAnomalyDetectorService(config.anomaly_detector)
        except ValueError:
            # Leave detector unset; FastAPI layer will raise if callers request Azure-backed detection
            self._azure_detector = None

    def run(self, payload: Dict[str, Any]) -> AgentResponse:
        series_payloads: List[Dict[str, Any]] = payload.get("series") or []
        if series_payloads:
            if not self._azure_detector:
                raise ValueError(
                    "Azure AI Anomaly Detector credentials missing. Set ANOMALY_DETECTOR_ENDPOINT/API_KEY."
                )
            azure_results = self._azure_detector.detect_multiple(series_payloads)
            max_score = max((res["maxSeverity"] for res in azure_results), default=0.0)
            is_anomaly = any(res["anomalyCount"] > 0 for res in azure_results)
            details = (
                f"Azure Anomaly Detector evaluated {len(series_payloads)} series; "
                f"max severity={max_score:.3f}."
            )
            return AgentResponse(
                anomalyScore=max_score,
                isAnomaly=is_anomaly,
                details=details,
                extras={
                    "engine": "azure-ai-anomalydetector",
                    "series": azure_results
                }
            )

        logs = self._ingestion.fetch_anomaly_logs()
        tables = logs.get("tables", [])
        if not tables:
            return AgentResponse(0.0, False, "No data returned", extras={})
        cleaned_rows = preprocessing.clean_rows(tables[0])
        metric_key = payload.get("metricKey", "TotalBytesSent")
        metric_series = preprocessing.extract_numeric_series(cleaned_rows, key=metric_key)
        normalized = preprocessing.normalize_metric(metric_series)
        iso_scores = anomaly_algorithms.isolation_forest_scores(normalized)
        stats_flags, mean, threshold = anomaly_algorithms.statistical_threshold(normalized)
        automl_scores = anomaly_algorithms.automl_placeholder(normalized)

        max_score = max(iso_scores + stats_flags + automl_scores, default=0.0)
        is_anomaly = max_score > 0.7
        details = (
            f"Evaluated {len(normalized)} points. Mean={mean:.4f} Threshold={threshold:.4f} "
            f"MaxScore={max_score:.3f}."
        )
        return AgentResponse(
            anomalyScore=max_score,
            isAnomaly=is_anomaly,
            details=details,
            extras={
                "isoScores": iso_scores,
                "statFlags": stats_flags,
                "automlScores": automl_scores,
                "metricKey": metric_key
            }
        )
