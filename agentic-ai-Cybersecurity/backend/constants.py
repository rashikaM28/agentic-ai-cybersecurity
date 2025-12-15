"""Global constants for the Agentic AI Cybersecurity backend.

Centralize all shared constant values here and reference this module
across the codebase instead of duplicating per-package constants.
"""

# Workflow metadata
CONCURRENT_STAGE_NAME = "concurrent_triple_stage"
CONCURRENT_STAGE_DESCRIPTION = (
    "Runs anomaly detection, network analysis, and translation agents concurrently "
    "and aggregates their results into a unified response."
)
