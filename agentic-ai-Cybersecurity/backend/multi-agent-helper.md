# Multi-Agent Helper

This document explains the business logic, execution flow, and line-by-line intent of the two Microsoft Agentic Framework services in the backend. Use it as a quick-reference when extending the anomaly detection or network analysis capabilities.

## 1. Business Logic Overview

- **Goal:** Provide a concurrent "fast detection" stage where dedicated agents interrogate Azure resources (Security Events, NSG diagnostics, firewall telemetry) via the MCP interface and surface anomaly signals to UI widgets (React/Angular).
- **Key Responsibilities:**
  - Hydrate configuration from environment variables so deployments remain portable across subscriptions/regions.
  - Authenticate against Azure AD (per [Azure best practices](https://learn.microsoft.com/en-us/azure/architecture/best-practices/index-best-practices)) using `ClientSecretCredential` before any Log Analytics query is submitted.
  - Execute resilient KQL queries through the MCP endpoint with retry/backoff logic to avoid transient-fault cascades.
  - Normalize/clean the log tables, align timestamps, and extract numeric series that drive three complementary anomaly scorers (Isolation Forest, sigma-threshold, AutoML-like rolling delta).
   - Expose REST endpoints that the front end can poll for anomaly scores, surge flags, and textual explanations.
   - Mirror Microsoft Agent Framework semantics by instantiating `AzureChatClient` participants and wiring them into the `ConcurrentBuilder` so future Azure workflows can reuse the same pattern.

## 2. End-to-End Sequence

```mermaid
sequenceDiagram
    autonumber
    participant UI as Frontend (React/Angular)
    participant API as FastAPI Backend
    participant Agent as Anomaly/Network Agent
    participant Ingest as LogIngestionService
    participant MCP as MCPServerConnection
    participant LA as Azure Log Analytics

    UI->>API: POST /api/anomaly-detection
    API->>Agent: run(payload)
    Agent->>Ingest: fetch_*_logs()
    Ingest->>MCP: query_logs(query, timespan)
    MCP->>LA: HTTPS POST workspace query
    LA-->>MCP: tables[] with diagnostics
    MCP-->>Ingest: JSON tables
    Ingest-->>Agent: cleaned telemetry
    Agent->>Agent: preprocess + run algorithms
    Agent-->>API: AgentResponse.to_dict()
    API-->>UI: JSON anomalyScore/isAnomaly/details
```

The `/api/network-analysis` call follows the same sequence, substituting network-specific KQL and heuristics.

### Concurrent Stage overlay

The new **Microsoft Agent Framework concurrent workflow** fan-outs the anomaly and network agents simultaneously. The `AzureChatClient` shim instantiates two participants (`azure_anomaly_agent`, `azure_network_agent`) with the instructions from `anomlies-detection-prompt.yaml`, and the `ConcurrentBuilder` composes them into an `AgentWorkflow`. Under the hood the builder relies on `ConcurrentWorkflowFramework` (see `backend/workflows/concurrent_stage.py`) which uses `asyncio` to schedule both agents on background executors so their MCP queries execute in parallel. The `/api/concurrent-stage` endpoint returns a single JSON envelope containing each agent response plus workflow telemetry (stage description and step metadata) so downstream orchestrators can trace which capability produced which signal.

## 3. Module Walkthrough (Line-by-Line Intent)

### `backend/config.py`
1. `"""Runtime configuration..."""` – documents the module purpose.
2. `from __future__ import annotations` – postpones evaluation of type hints, avoiding circular imports.
3. `import os`, `dataclasses`, `typing` – standard libraries for environment lookups and type contracts.
4. `@dataclass(frozen=True) class AzureAuthConfig` – immutable container for tenant/client credentials.
5. `from_env()` – reads `AZURE_TENANT_ID`, etc., inserting placeholder defaults for local testing.
6. `@dataclass(frozen=True) class MCPServerConfig` – stores MCP endpoint, API URL template, and workspace id.
7. `from_env()` – hydrates MCP settings and the Log Analytics workspace id from env vars.
8. `AgentEndpointConfig` – describes REST path/method pairs for each agent.
9. `ServiceConfig` – aggregates Azure auth, MCP config, and the endpoint map.
10. `ServiceConfig.load()` – constructs the default configuration by calling the helper loaders and registering both endpoints.
11. `DEFAULT_CONFIG` – eagerly loads the structure for dependency injection elsewhere.
12. `override_defaults(...)` – convenience function that builds a new `ServiceConfig` without mutating `DEFAULT_CONFIG` (useful in tests or alternate deployments).

### `backend/mcp_client.py`
1. Module docstring + imports – sets up logging, timeouts, `requests`, and Azure Identity dependencies.
2. `LOGGER` & `LOG_ANALYTICS_SCOPE` – constants for diagnostic logging and OAuth scope.
3. `class MCPServerConnection` – wrapper responsible for token acquisition and HTTPS calls.
4. `__init__` – builds a `ClientSecretCredential` using the `AzureAuthConfig` values and captures `MCPServerConfig`.
5. `_get_token()` – exchanges client credentials for an Azure AD token targeted at Log Analytics.
6. `query_logs(...)` – core method that:
   - Formats the workspace-specific URL
   - Builds the JSON payload with optional `timespan`
   - Loops for `retries`, each time acquiring a token and issuing `requests.post(...)`
   - Raises after the final attempt while logging warnings to aid reactive monitoring.

### `backend/services/log_ingestion.py`
1. Defines reusable KQL strings for anomalies vs. network telemetry.
2. `LogIngestionService.__init__` – instantiates `MCPServerConnection` once per agent to avoid redundant credential churn.
3. `fetch_anomaly_logs` / `fetch_network_logs` – thin wrappers that supply the proper KQL and timespan window.

### `backend/services/preprocessing.py`
1. `align_timestamps` – sorts rows by the given timestamp column for consistent chronology.
2. `normalize_metric` – min/max normalizes numeric sequences so algorithms are scale-independent.
3. `clean_rows` – maps column metadata to each row’s values, producing dicts that downstream functions can access by name.
4. `extract_numeric_series` – pulls a single numeric column into a list of floats, ignoring non-numeric entries.

### `backend/services/anomaly_algorithms.py`
1. Tries to import `IsolationForest`; gracefully degrades when scikit-learn isn’t installed (important for light deployments).
2. `isolation_forest_scores` – fits the model on normalized values and converts decision scores to bounded [0, 1] anomaly intensities.
3. `statistical_threshold` – calculates mean, standard deviation, and a sigma-based threshold; returns binary flags plus diagnostics.
4. `automl_placeholder` – emulates AutoML anomaly delta detection by measuring deviations from a rolling average.

### `backend/agents/base.py`
1. `AgentResponse` dataclass – canonical output structure containing score, boolean decision, human-readable details, and `extras` for UI charts.
2. `BaseAgent.run()` – protocol definition ensuring derived agents implement `run(payload)`.

### `backend/agents/anomaly_detection_agent.py`
1. Class metadata (`name`, `description`) – fed back to the Agentic Framework for discovery.
2. `__init__` – wires in `LogIngestionService` using the shared config.
3. `run(...)` sequence:
   1. `fetch_anomaly_logs()` – acquires Security Events from Azure Monitor.
   2. Guard clause returns zero scores when no data arrives.
   3. `preprocessing.clean_rows(...)` – converts KQL table arrays to dict rows and orders them by time.
   4. `metric_key` fallback – defaults to `TotalBytesSent` but honors overrides coming from the REST payload.
   5. `extract_numeric_series` + `normalize_metric` – shapes the data for downstream scorers.
   6. Calls the three algorithms (`isolation_forest_scores`, `statistical_threshold`, `automl_placeholder`).
   7. `max_score` – aggregates the strongest signal to represent the final anomaly score.
   8. `is_anomaly` – boolean flag using a 0.7 threshold.
   9. `details` – composes a textual explanation with descriptive statistics.
   10. Returns `AgentResponse` with the computed values plus algorithm traces inside `extras` for UI charts and auditing.

### `backend/agents/network_analysis_agent.py`
1. Mirrors the pattern of the anomaly agent but targets NSG/firewall telemetry.
2. `metric_key` defaults to `Count`, reflecting NSG rule counter tables.
3. `_burst_score` – approximates surge detection by comparing the peak value against the rolling average and clamping to 1.0.
4. `_lateral_movement_indicator` – inspects rule names for suspicious keywords (deny/block/RDP/SMB) and converts the ratio to a normalized risk score.
5. Final `AgentResponse` surfaces both surge and lateral metrics so consumers can display stacked visuals.

Both agent classes now expose a `workflow_manifest` dictionary that ties their capabilities/output schema to the **Concurrent Workflow** stage, enabling planner components in the Microsoft Agentic Framework to reason about which agents can co-run within the fast detection phase.

### `backend/app.py`
1. Sets up FastAPI metadata so the Swagger UI accurately reflects the service.
2. Defines `AnomalyDetectionRequest` and `NetworkAnalysisRequest` `BaseModel`s – enforcing schema validation for incoming REST payloads.
3. Instantiates the two agent classes once at module import time to reuse MCP connections and then registers them with the `AzureChatClient` handles so the Microsoft Agent Framework builder can reason about their metadata.
4. `/api/anomaly-detection` & `/api/network-analysis` endpoints:
   - Deserialize the request body into the Pydantic model.
   - Call `run()` on the relevant agent and return `AgentResponse.to_dict()`.
   - Catch unexpected exceptions and wrap them in HTTP 500 responses for safer fault isolation.
5. `/api/concurrent-stage` is an `async` endpoint that invokes `_agent_workflow.run_stage_async(...)`, aggregates both results, and surfaces workflow telemetry. Use this when the front end wants tightly synchronized anomaly + network insights in a single call. The same workflow also powers `/api/prompt-dispatch` when the inferred intent requires both agents.

## 4. Extending the Agents

- **Adding new telemetry sources:** introduce another query key in `LOG_QUERIES`, extend `LogIngestionService`, and inject that data into a new `BaseAgent` subclass.
- **Changing detection thresholds:** adjust the boolean cutoff values (`0.7`, `0.65`) or augment the `extras` payload with additional context (e.g., Sentinel UEBA entity scores).
- **Operational readiness:** wire `LOGGER` output into Azure Monitor App Insights, and configure retries/alerts per the Azure Well-Architected reliability pillar to keep ingestion resilient under transient faults.
