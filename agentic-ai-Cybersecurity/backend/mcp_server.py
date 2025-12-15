"""
MCP Server for Azure Translation Proxy

This FastAPI app exposes a /mcp/translate endpoint that acts as a proxy between clients (e.g., backend, Postman)
and the Azure Translate API. It enforces segregation of duties by using the shared TranslateRequest model from models/requests.py.

Flow:
    1. Client sends a POST request to /mcp/translate with a TranslateRequest payload (text, to, from_lang).
    2. The MCP server loads Azure Translate credentials from environment variables (using python-dotenv to load from .env file).
    3. The request is forwarded to the Azure Translate API using the provided parameters.
    4. The Azure response is returned directly to the client, or an error is raised if the call fails.

Environment variables required (should be set in a .env file in the project root):
    - AZURE_TRANSLATE_ENDPOINT: The endpoint URL for Azure Translate.
    - AZURE_TRANSLATE_KEY: The API key for Azure Translate.
    - AZURE_TRANSLATE_REGION: The Azure region for the Translate resource.

How environment variables are loaded:
    - The server uses `from dotenv import load_dotenv; load_dotenv()` to load variables from the .env file at startup.
    - Make sure to install python-dotenv: `pip install python-dotenv`

For local test: uvicorn backend.mcp_server:app --reload
"""

from fastapi import FastAPI, HTTPException
import requests
import traceback
import logging
import os
from backend.models.requests import TranslateRequest
from dotenv import load_dotenv
from typing import Dict, Any, List
from azure.identity import ClientSecretCredential
from backend.services.anomalies_queries import (
    KQL_SECURITY_ALERTS,
    KQL_UEBA,
    KQL_ML_BASED,
)


logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("mcp_server")

 # Load environment variables from .env file at startup
load_dotenv()

# Load Azure Translate API configuration from environment (populated by .env file)
AZURE_TRANSLATE_ENDPOINT = os.getenv("AZURE_TRANSLATE_ENDPOINT")
AZURE_TRANSLATE_KEY = os.getenv("AZURE_TRANSLATE_KEY")
AZURE_TRANSLATE_REGION = os.getenv("AZURE_TRANSLATE_REGION")  # Ensure this environment variable is set

# Load Azure AD credentials for Log Analytics once (avoid duplicate getenv calls)
AZURE_TENANT_ID = os.getenv("AZURE_TENANT_ID")
AZURE_CLIENT_ID = os.getenv("AZURE_CLIENT_ID")
AZURE_CLIENT_SECRET = os.getenv("AZURE_CLIENT_SECRET")

app = FastAPI(
    title="MCP Server",
    version="1.0.0",
    openapi_url="/openapi.json",
    docs_url="/docs",
    redoc_url="/redoc",
)
# OpenTelemetry disabled for this service

@app.post("/mcp/translate")
def mcp_translate(req: TranslateRequest):
    """
    Proxy endpoint for translation requests.

    Args:
        req (TranslateRequest): The translation request payload (text, to, from_lang).

    Returns:
        The JSON response from Azure Translate API.

    Raises:
        HTTPException: If Azure credentials are missing or the API call fails.
    """
    print("===AZURE_TRANSLATE_ENDPOINT ===",AZURE_TRANSLATE_ENDPOINT)
    
    if not AZURE_TRANSLATE_ENDPOINT or not AZURE_TRANSLATE_KEY:
        raise HTTPException(status_code=500, detail="Azure Translate config missing")
    
    # Build Azure Translate API URL
    url = f"{AZURE_TRANSLATE_ENDPOINT}/translate?api-version=3.0&to={req.to}"
    print("===INSIDE MCP SERVER TRANSLATE ===", url)
    
    if req.from_lang:
        url += f"&from={req.from_lang}"
    print("===Azure API url ===", url)
    headers = {
        "Ocp-Apim-Subscription-Key": AZURE_TRANSLATE_KEY,
        "Content-Type": "application/json",
        "Ocp-Apim-Subscription-Region": AZURE_TRANSLATE_REGION
    }
    body = [{"Text": req.text}]

    # Forward request to Azure Translate API
    try:
        
        resp = requests.post(url, headers=headers, json=body)
        resp.raise_for_status()
        # Log incoming request payload
        print(f"Received /mcp/translate request: {req.dict()}")
        logger.info("/mcp/translate payload: %s", req.dict())
        
        result = resp.json()
        # Attach external service URL while preserving Azure response shape
        if isinstance(result, list) and len(result) > 0 and isinstance(result[0], dict):
            result[0]["externalServiceUrl"] = url
            return result[0]
        if isinstance(result, dict):
            result["externalServiceUrl"] = url
        return result
      
    except Exception as e:
        logger.info("/mcp/translate payload: %s", req.dict())
        # Log full traceback to server log for debugging
        logger.error("\n--- MCP Server Error Traceback ---\n%s--- End Traceback ---\n", traceback.format_exc())
        raise HTTPException(status_code=500, detail=f"{type(e).__name__}: {e}")

# ===== Azure Anomalies Detection ===================================
# ===== Azure Log Analytics UEBA/ML/Security anomalies endpoint =====
LOG_ANALYTICS_SCOPE = "https://api.loganalytics.io/.default"

def _get_bearer_token() -> str:
    if not all([AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET]):
        raise HTTPException(status_code=500, detail="Missing Azure AD credentials: AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET")
    cred = ClientSecretCredential(tenant_id=AZURE_TENANT_ID, client_id=AZURE_CLIENT_ID, client_secret=AZURE_CLIENT_SECRET)
    return cred.get_token(LOG_ANALYTICS_SCOPE).token

def _query_log_analytics(workspace_id: str, query: str) -> Dict[str, Any]:
    if not workspace_id:
        # Graceful fallback: return empty result with error info
        return {"tables": [], "error": "Missing AZURE_LOG_ANALYTICS_WORKSPACE_ID"}
    url = f"https://api.loganalytics.io/v1/workspaces/{workspace_id}/query"
    headers = {
        "Authorization": f"Bearer {_get_bearer_token()}",
        "Content-Type": "application/json",
    }
    resp = requests.post(url, headers=headers, json={"query": query})
    resp.raise_for_status()
    data = resp.json()
    # Include the external service URL for observability
    if isinstance(data, dict):
        data["externalServiceUrl"] = url
    return data

def _normalize_table_result(raw: Dict[str, Any]) -> List[Dict[str, Any]]:
    tables = raw.get("tables", [])
    if not tables:
        return []
    table = tables[0]
    cols = [c["name"] for c in table.get("columns", [])]
    normalized: List[Dict[str, Any]] = []
    for row in table.get("rows", []):
        item = {cols[i]: row[i] for i in range(len(cols))}
        normalized.append(item)
    return normalized

@app.get("/mcp/anomalies")
def get_anomalies():
    """Return UEBA/ML/Security anomalies from Azure Log Analytics.
    Env required: AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, AZURE_LOG_ANALYTICS_WORKSPACE_ID
    """
    try:
        workspace_id = os.getenv("AZURE_LOG_ANALYTICS_WORKSPACE_ID")
        if not workspace_id:
            return {
                "items": [],
                "error": "Missing AZURE_LOG_ANALYTICS_WORKSPACE_ID",
                "hint": "Set AZURE_TENANT_ID, AZURE_CLIENT_ID, AZURE_CLIENT_SECRET, and AZURE_LOG_ANALYTICS_WORKSPACE_ID in .env",
            }
        # Import KQL from centralized queries module
        kql_security_alerts = KQL_SECURITY_ALERTS
        kql_ueba = KQL_UEBA
        kql_ml_based = KQL_ML_BASED

        results: List[Dict[str, Any]] = []
        for kql in (kql_security_alerts, kql_ueba, kql_ml_based):
            raw = _query_log_analytics(workspace_id, kql)
            rows = _normalize_table_result(raw)
            for item in rows:
                normalized = {
                    "time": item.get("TimeGenerated"),
                    "alertName": item.get("AlertName"),
                    "description": item.get("Description"),
                    "severity": item.get("Severity"),
                    "provider": item.get("ProviderName", item.get("ProductName")),
                    "entities": item.get("Entities"),
                    "compromisedEntity": item.get("CompromisedEntity"),
                    "sourceIp": item.get("SourceIP"),
                    "destinationIp": item.get("DestinationIP"),
                    "location": item.get("Location") or item.get("Geo"),
                    "anomalyScore": item.get("AnomalyScore"),
                }
                results.append(normalized)
        return {"items": results, "externalServiceUrl": f"https://api.loganalytics.io/v1/workspaces/{workspace_id}/query"}
    except HTTPException:
        raise
    except Exception as exc:
        logger.error("/mcp/anomalies error: %s\n%s", exc, traceback.format_exc())
        return {"items": [], "error": str(exc)}
