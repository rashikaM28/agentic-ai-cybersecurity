"""Utility helpers for data cleaning and timestamp alignment."""
from __future__ import annotations

from typing import Any, Dict, Iterable, List, Tuple


def align_timestamps(rows: Iterable[Dict[str, Any]], key: str = "TimeGenerated") -> List[Dict[str, Any]]:
    ordered = sorted(rows, key=lambda item: item.get(key, ""))
    return ordered


def normalize_metric(values: Iterable[float]) -> List[float]:
    values_list = list(values)
    if not values_list:
        return []
    _min = min(values_list)
    _max = max(values_list)
    span = _max - _min or 1
    return [(val - _min) / span for val in values_list]


def clean_rows(table: Dict[str, Any], timestamp_key: str = "TimeGenerated") -> List[Dict[str, Any]]:
    columns: List[Dict[str, str]] = table.get("columns", [])
    column_names = [col.get("name", f"column_{idx}") for idx, col in enumerate(columns)]
    cleaned: List[Dict[str, Any]] = []
    for row in table.get("rows", []):
        normalized_row = {column_names[idx]: value for idx, value in enumerate(row)}
        cleaned.append(normalized_row)
    return align_timestamps(cleaned, key=timestamp_key)


def extract_numeric_series(rows: Iterable[Dict[str, Any]], key: str) -> List[float]:
    series = []
    for row in rows:
        value = row.get(key)
        if isinstance(value, (int, float)):
            series.append(float(value))
    return series
