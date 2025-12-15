"""Utilities for loading agent instructions from YAML prompts."""
from __future__ import annotations

from pathlib import Path
from typing import Any, Dict

import yaml

PROMPT_FILE = Path(__file__).parent / "anomlies-detection-prompt.yaml"

def load_agent_instructions() -> Dict[str, Dict[str, Any]]:
    """Return the agent instruction spec from the YAML definition."""

    # Step 1: Ensure the YAML exists so startup fails fast when instructions are missing.
    if not PROMPT_FILE.exists():
        raise FileNotFoundError(f"Prompt definition not found: {PROMPT_FILE}")

    # Step 2: Parse the YAML file into a Python dict.
    with PROMPT_FILE.open("r", encoding="utf-8") as handle:
        document = yaml.safe_load(handle)

    # Step 3: Extract the agent section (guarding against malformed files).
    agents = document.get("agents", {}) if isinstance(document, dict) else {}

    # Step 4: Return just the anomaly/network instruction payloads for the app module.
    return {
        "anomaly": agents.get("anomaly", {}),
        "network": agents.get("network", {})
    }
