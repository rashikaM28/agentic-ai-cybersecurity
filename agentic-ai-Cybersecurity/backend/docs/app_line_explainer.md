# `app.py` Line-by-Line Logic

> Source: `backend/app.py` (FastAPI surface area for Microsoft Agentic concurrent workflows)
>
> Use this document to understand what each block/line in the module is responsible for. Line numbers follow the current file in this repository.

| Line(s) | Code Snippet | Explanation |
| --- | --- | --- |
| 1-7 | Module docstring and execution summary | Documents the purpose of the file and enumerates the high-level execution flow so future maintainers know the service responsibilities before reading code. |
| 8 | `from __future__ import annotations` | Enables postponed evaluation of annotations so type hints can refer to classes defined later (avoids circular imports). |
| 11-12 | `from fastapi import FastAPI, HTTPException` | Imports FastAPI primitives that provide routing and HTTP error handling. |
| 15 | `from .agent_framework import AzureChatClient, ConcurrentBuilder` | Pulls in the internal shims that emulate Microsoft Agent Framework semantics for AzureChatClient and workflow builders. |
| 17 | `from .agents.anomaly_detection_agent import ...` / `network_analysis_agent` | Imports concrete anomaly/network agent implementations directly from their modules to avoid circular init. |
| 18 | `from .config import DEFAULT_CONFIG` | Retrieves the shared configuration (Azure credentials, MCP endpoints) used by every component. |
| 20-26 | `from .models import ...` | Imports the Pydantic request models that validate inbound payloads plus the prompt-dispatch schema. |
| 27 | `from .prompt_loader import load_agent_instructions` | Adds the helper that reads agent names/instructions from the YAML prompt definition. |
| 30 | `app = FastAPI(...)` | Instantiates the FastAPI application with title/version metadata for Swagger/UI. |
| 32-33 | `_anomaly_agent = ...` / `_network_agent = ...` | Creates singleton instances of each agent so MCP connections and model state can be reused across requests. |
| 36 | `_agent_specs = load_agent_instructions()` | Parses `anomlies-detection-prompt.yaml` to obtain participant names/instructions. |
| 37 | `_chat_client = AzureChatClient(DEFAULT_CONFIG)` | Creates the AzureChatClient shim that mimics how Agent Framework agents are registered. |
| 39-42 | `_anomaly_participant = ...` block | Uses the chat client to create the anomaly participant with instructions from YAML, then binds the concrete anomaly agent implementation through `attach_runner`. |
| 44-47 | `_network_participant = ...` block | Mirrors the above for the network participant, wiring instructions and the network agent runner. |
| 50-53 | `_agent_workflow = (ConcurrentBuilder(...).participants(...).build())` | Feeds both participants into the ConcurrentBuilder, producing a workflow wrapper that orchestrates the two agents concurrently per Microsoft Agent Framework conventions. |
| 57-73 | `_infer_prompt_intent` function | Normalizes the free-form prompt, checks keyword tuples to infer whether the caller wants anomaly, network, or both agents, and defaults to `both` when ambiguous. |
| 76-101 | `run_anomaly_detection` endpoint | FastAPI route for `/api/anomaly-detection`: validates payload, invokes `_anomaly_agent.run`, serializes the response, and translates unexpected failures into HTTP 500 responses. |
| 104-129 | `run_network_analysis` endpoint | Same pattern as above but calls `_network_agent.run` and serves `/api/network-analysis`. |
| 132-154 | `run_concurrent_stage` async endpoint | Handles `/api/concurrent-stage`: awaits `_agent_workflow.run_stage_async`, then returns stage metadata, per-agent results, and telemetry. Errors become HTTP 500 responses. |
| 157-209 | `run_prompt_dispatch` async endpoint | Accepts `AgentPromptRequest`, infers intent, validates required payloads via `_require_payload`, executes the appropriate agent(s), and when needed reruns the concurrent workflow so callers can trigger both agents through natural-language prompts. |
| 165-174 (nested) | `_require_payload` helper | Raises HTTP 422 if the caller requested an agent but omitted its structured payload, preventing partial execution. |
| 175-188 | Intent-specific branches | Execute the anomaly-only or network-only agent synchronously when the inferred intent requests a single capability. |
| 190-203 | Concurrent branch | Validates both payloads, awaits `_agent_workflow.run_stage_async`, and returns intent, stage metadata, results, and telemetry for downstream consumers. |
| 204-209 | Exception handling | Re-raises HTTP exceptions untouched; wraps other exceptions as HTTP 500s for defensive logging/observability. |

Keep this table synchronized whenever `app.py` changes so every line continues to have a documented rationale. Update the line spans if code shifts significantly.
