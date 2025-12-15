"""FastAPI service exposing the concurrent agentic workflow.

Flow (single prompt → unified response):
- Client sends a single prompt to /api/agentic-end-to-end
- LLMReasoner interprets the prompt and fetches MCP function list
- Dispatcher triggers three agents concurrently (anomaly, network, translator)
- Aggregator merges per‑agent outputs into one unified response

Endpoints
- /api/agentic-end-to-end: Accepts a single prompt and returns unified response.
"""

from __future__ import annotations

import logging
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from datetime import datetime
import os
from dotenv import load_dotenv

from backend.config import DEFAULT_CONFIG
from backend.models.requests import TranslateRequest
from backend.models.responses import TranslateResponse
from backend.mcp_client import mcp_translate
from backend.workflow.agentic_workflow import (
	LLMReasoner,
	Dispatcher,
	Aggregator,
	AnomaliesAgent,
	NetworkAnalyzerAgent,
	TranslatorAgent,
)
from backend.workflow.ms_agentic_workflow import MsAgenticOrchestrator
from backend.models.requests import PromptOnlyRequest

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("agentic_ai_cybersecurity.api")

app = FastAPI(title="Agentic AI Cybersecurity", version="1.0.0")

# Load environment variables from .env so USE_MS_AGENTIC and others are available
load_dotenv()

# CORS for local dev and Postman/SPA callers
app.add_middleware(
	CORSMiddleware,
	allow_origins=["*"],
	allow_credentials=True,
	allow_methods=["*"],
	allow_headers=["*"],
)

# Initialize agent wrappers (long‑lived singletons)
_anomaly = AnomaliesAgent(DEFAULT_CONFIG)
_network = NetworkAnalyzerAgent(DEFAULT_CONFIG)
_translator = TranslatorAgent(DEFAULT_CONFIG)


@app.get("/healthz")
async def healthz():
	"""Basic health endpoint for readiness/liveness checks."""
	return {"status": "ok", "service": "agentic-api"}

@app.on_event("startup")
async def on_startup():
	logger.info("Agentic API starting up")
	logger.info("Configured agents: anomaly=%s network=%s translator=%s", bool(_anomaly), bool(_network), bool(_translator))


@app.post("/api/agentic-end-to-end")
async def agentic_end_to_end(payload: PromptOnlyRequest):
	"""Run prompt → reasoner → dispatcher (concurrent) → aggregator and return unified response.

	Steps
	-----
	1) Receive prompt from client
	2) LLMReasoner: interpret prompt and retrieve MCP methods
	3) Dispatcher: run three agents concurrently (async)
	4) Aggregator: return unified response object
	"""
	try:
		# Step 2: Interpret prompt and fetch MCP methods
		reasoner = LLMReasoner()
		flow_status = [{"step": "received", "ts": datetime.utcnow().isoformat() + "Z"}]
		decision = reasoner.decide(prompt=payload.prompt)
		logger.info("Received PROMPT: %s", payload)
		
        # Step 3: Execute agents concurrently (MS Agentic Framework if enabled ``)
		_use_ms_env = os.getenv("USE_MS_AGENTIC", "0")
		use_ms = str(_use_ms_env).strip().lower() in ("1", "true", "yes")
		print("Currently using Agentic Workflow ", "microsoft-agentic-framework" if use_ms else "asyncio-dispatcher")
		flow_status.append({"step": "reasoned", "ts": datetime.utcnow().isoformat() + "Z"})
		flow_status.append({"step": "dispatch-start", "ts": datetime.utcnow().isoformat() + "Z"})
		if use_ms:
			orchestrator = MsAgenticOrchestrator(_anomaly, _network, _translator)
			try:
				results_pkg = await orchestrator.run_concurrent(
					prompt=decision["prompt"],
					intent=decision["intent"],
					translator_text=payload.text,
					translator_to=payload.to,
					translator_from=payload.from_lang,
				)
				flow_status.append({"step": "ms-agentic", "ts": datetime.utcnow().isoformat() + "Z"})
			except RuntimeError as rte:
				print("MS Agentic SDK error; falling back to asyncio dispatcher:", rte)
		else:
			dispatcher = Dispatcher(_anomaly, _network, _translator)
			results_pkg = await dispatcher.run_concurrent(
				prompt=decision["prompt"],
				mcp_paths=decision["mcp"]["paths"],
				intent=decision["intent"],
				translator_text=payload.text,
				translator_to=payload.to,
				translator_from=payload.from_lang,
			)
		flow_status.append({"step": "dispatch-complete", "ts": datetime.utcnow().isoformat() + "Z"})

		# Support new structure from dispatcher: {"results": ..., "agentStatuses": ...}
		if isinstance(results_pkg, dict) and "results" in results_pkg:
			results = results_pkg.get("results", {})
			agent_statuses = results_pkg.get("agentStatuses", [])
		else:
			results = results_pkg  # backward compatibility
			agent_statuses = []
		# Step 4: Aggregate and return unified response
		unified = Aggregator(
			prompt=decision["prompt"],
			mcp=decision["mcp"],
			intent=decision["intent"],
			results=results,
		)
		flow_status.append({"step": "aggregated", "ts": datetime.utcnow().isoformat() + "Z"})

		# Prepare top-level agenticAIRunning attribute based on orchestrator
		agentic_msg = (
			"Microsoft Agentic Framework executed"
			if use_ms else
			"asyncio-dispatcher agentic framework Executed"
		)

		# Build final response ensuring agenticAIRunning is the first attribute
		final_unified = {"agenticAIRunning": agentic_msg, **unified}

		# Attach detailed status and orchestrator flags
		final_unified["status"] = {
			"flow": flow_status,
			"agents": agent_statuses,
		}
		final_unified["orchestrator"] = {
			"msAgentic": use_ms,
			"engine": "microsoft-agentic-framework" if use_ms else "asyncio-dispatcher",
		}
		return final_unified
	except Exception as exc:
		logger.exception("/api/agentic-end-to-end failed")
		raise HTTPException(status_code=500, detail=str(exc))

@app.post("/api/translate", response_model=TranslateResponse)
async def translate(req: TranslateRequest):
    """Translate text via MCP server proxy to Azure Translator.

    Sample Request (JSON):
    {
        "text": "Hello world",
        "to": "es",
        "from_lang": "en"
    }
    """
    try:
        result = mcp_translate(req)
        return TranslateResponse(**result)
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

