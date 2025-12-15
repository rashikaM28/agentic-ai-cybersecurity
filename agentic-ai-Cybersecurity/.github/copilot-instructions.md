# Copilot Instructions for agentic-ai-Cybersecurity

## Project Architecture
- **Backend** (`backend/`): Python FastAPI app for cybersecurity anomaly detection. Key submodules:
  - `agent_framework/`: Core agent orchestration and workflow logic.
  - `agents/`: Implements specific agents (e.g., anomaly detection, network analysis). Each agent is a Python class.
  - `models/`: Data models for requests and responses.
  - `services/`: Algorithms, Azure integration, and log processing.
  - `workflows/`: Multi-stage/concurrent workflow logic.
- **Frontend** (`prototype/`): Static HTML/JS prototype for interacting with backend endpoints. Not a full SPA.

## Key Workflows
- **Run backend**: `uvicorn backend.app:app --reload`
- **Install dependencies**: `pip install -r backend/requirements.txt`
- **Azure AI Anomaly Detector**: Requires `.env` file in repo root with `ANOMALY_DETECTOR_ENDPOINT` and `ANOMALY_DETECTOR_API_KEY`.
- **API**: Main endpoint is `/api/anomaly-detection` (see backend/README.md for sample payload).
- **Fallback logic**: If Azure credentials are missing, falls back to local anomaly detection algorithms.

## Patterns & Conventions
- **Agent pattern**: Each agent inherits from a base class in `agents/base.py` and is registered in the workflow.
- **Prompt-driven**: Prompts and instructions for agents are stored as YAML/MD in `backend/`.
- **Data flow**: Frontend sends logs/metrics to backend, which routes to agents and returns results.
- **Extensibility**: Add new agents by subclassing `agents/base.py` and registering in the workflow.
- **Error handling**: API returns explicit errors (e.g., HTTP 500 if Azure config is missing).

## Integration Points
- **Azure AI Anomaly Detector**: Used for time-series anomaly detection if configured.
- **Legacy/statistical detection**: Used as fallback or for non-time-series data.

## Examples
- See `backend/README.md` for sample API payloads and setup steps.
- See `backend/agents/anomaly_detection_agent.py` for agent implementation pattern.

## Tips for AI Agents
- Prefer using existing agent and workflow patterns for new features.
- Reference YAML/MD prompt files for agent instructions.
- Always validate `.env` and Azure config before running detection.
- Use explicit error messages for missing/invalid config.

---
For more details, see `backend/README.md` and code comments in each module.
