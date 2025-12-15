"""Azure AI Anomaly Detector client wrapper used by the anomaly agent."""
from __future__ import annotations

from datetime import datetime
from typing import Iterable, List, Sequence

from azure.ai.anomalydetector import AnomalyDetectorClient
from azure.ai.anomalydetector.models import (
    TimeGranularity,
    TimeSeriesPoint,
    UnivariateDetectionOptions
)
from azure.core.credentials import AzureKeyCredential
from azure.core.exceptions import HttpResponseError

from ..config import AzureAnomalyDetectorConfig

_GRANULARITY_MAP = {
    "year": TimeGranularity.YEARLY,
    "month": TimeGranularity.MONTHLY,
    "week": TimeGranularity.WEEKLY,
    "day": TimeGranularity.DAILY,
    "hour": TimeGranularity.HOURLY,
    "minute": TimeGranularity.PER_MINUTE,
    "second": TimeGranularity.PER_SECOND,
}


class AzureAnomalyDetectorService:
    """Encapsulates all direct calls to Azure AI Anomaly Detector."""

    def __init__(self, config: AzureAnomalyDetectorConfig, *, default_granularity: str = "minute") -> None:
        if not config.endpoint or "://" not in config.endpoint:
            raise ValueError("Azure Anomaly Detector endpoint is not configured.")
        if not config.api_key or config.api_key.startswith("<"):
            raise ValueError("Azure Anomaly Detector API key is not configured.")
        self._client = AnomalyDetectorClient(config.endpoint, AzureKeyCredential(config.api_key))
        self._default_granularity = default_granularity

    def detect_series(
        self,
        *,
        name: str,
        points: Sequence[dict],
        granularity: str | None = None,
        sensitivity: int | None = None
    ) -> dict:
        """Run Azure detection over a single named series and return structured metadata."""

        azure_points = [
            TimeSeriesPoint(timestamp=self._ensure_datetime(point["timestamp"]), value=float(point["value"]))
            for point in points
        ]
        if len(azure_points) < 12:
            raise ValueError("Azure Anomaly Detector requires at least 12 data points per series.")

        options = UnivariateDetectionOptions(
            series=azure_points,
            granularity=self._resolve_granularity(granularity),
            sensitivity=sensitivity,
        )

        try:
            response = self._client.detect_univariate_entire_series(options)
        except HttpResponseError as exc:  # pragma: no cover - network/client errors
            raise ValueError(f"Azure Anomaly Detector request failed: {exc.message}") from exc

        severities = response.severity or []
        anomaly_flags = response.is_anomaly or []
        anomalies: List[dict] = []
        for idx, flag in enumerate(anomaly_flags):
            if flag:
                anomalies.append(
                    {
                        "timestamp": azure_points[idx].timestamp.isoformat(),
                        "value": azure_points[idx].value,
                        "severity": severities[idx] if severities else None,
                        "expectedValue": (response.expected_values or [None])[idx],
                        "upperMargin": (response.upper_margins or [None])[idx],
                        "lowerMargin": (response.lower_margins or [None])[idx],
                    }
                )

        max_severity = max(severities, default=0.0)
        return {
            "metric": name,
            "maxSeverity": max_severity,
            "anomalyCount": len(anomalies),
            "anomalies": anomalies,
            "granularity": (granularity or self._default_granularity).lower(),
        }

    def detect_multiple(
        self,
        series_payloads: Iterable[dict]
    ) -> List[dict]:
        """Run detection for each payload and return their results."""

        results: List[dict] = []
        for series in series_payloads:
            results.append(
                self.detect_series(
                    name=series.get("name", "metric"),
                    points=series.get("points", []),
                    granularity=series.get("granularity"),
                    sensitivity=series.get("sensitivity"),
                )
            )
        return results

    def _resolve_granularity(self, granularity: str | None) -> TimeGranularity:
        key = (granularity or self._default_granularity).lower()
        return _GRANULARITY_MAP.get(key, TimeGranularity.PER_MINUTE)

    @staticmethod
    def _ensure_datetime(value) -> datetime:
        if isinstance(value, datetime):
            return value
        if isinstance(value, str):
            return datetime.fromisoformat(value)
        raise TypeError("time-series points must provide datetime-compatible timestamps")
