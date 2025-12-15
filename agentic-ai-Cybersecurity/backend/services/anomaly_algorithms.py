"""Algorithmic utilities for anomaly and network detection."""
from __future__ import annotations

from typing import Iterable, List, Tuple

try:
    from sklearn.ensemble import IsolationForest  # type: ignore
except Exception:  # pragma: no cover - sklearn is optional
    IsolationForest = None  # type: ignore


def isolation_forest_scores(values: Iterable[float]) -> List[float]:
    data = [[value] for value in values]
    if IsolationForest is None or not data:
        return [0.0 for _ in data]
    model = IsolationForest(n_estimators=100, contamination="auto", random_state=42)
    model.fit(data)
    scores = model.decision_function(data)
    normalized = [max(0.0, min(1.0, -score)) for score in scores]
    return normalized


def statistical_threshold(values: Iterable[float], sigma: float = 3.0) -> Tuple[List[float], float, float]:
    vals = list(values)
    if not vals:
        return [], 0.0, 0.0
    mean = sum(vals) / len(vals)
    variance = sum((value - mean) ** 2 for value in vals) / len(vals)
    std_dev = variance ** 0.5
    threshold = mean + sigma * std_dev
    flags = [1.0 if value > threshold else 0.0 for value in vals]
    return flags, mean, threshold


def automl_placeholder(values: Iterable[float]) -> List[float]:
    vals = list(values)
    if not vals:
        return []
    rolling = []
    window = 5
    for index, value in enumerate(vals):
        left = max(0, index - window)
        sub_series = vals[left:index + 1]
        avg = sum(sub_series) / len(sub_series)
        rolling.append(abs(value - avg))
    max_delta = max(rolling) or 1
    return [delta / max_delta for delta in rolling]
