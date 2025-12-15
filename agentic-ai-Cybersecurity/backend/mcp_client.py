
from __future__ import annotations
import os
import logging
from typing import Any, Dict, Optional, Tuple
import re
import requests
from .config import MCPServerConfig  # retained for future use
from backend.models.requests import TranslateRequest


"""
MCP client helpers for backend integration.

Provides thin HTTP client wrappers used by FastAPI endpoints to talk to the MCP server.
- `mcp_translate`: POSTs a translation request (`TranslateRequest`) to `/mcp/translate` on the MCP server.
- `mcp_get_anomalies`: GETs normalized anomalies from `/mcp/anomalies` on the MCP server.
- `MCPServerConnection`: (future use) example wrapper for Azure auth and MCP connectivity patterns.

Usage: Backend routes import these helpers and delegate to the MCP server so Azure calls remain isolated there.
"""

# Resolve MCP base URL once so all helpers reuse the same origin
MCP_BASE_URL = os.getenv("MCP_SERVER_URL", "http://localhost:8000").rstrip("/")

def mcp_translate(req: TranslateRequest) -> Dict[str, Any]:
    """Send a translation request to the MCP server.

    - Builds the MCP translate URL from `MCP_SERVER_URL` env (defaults to `http://localhost:8000`).
    - Sends the validated `TranslateRequest` body as JSON.
    - Returns the MCP server JSON payload (already normalized to a dict on server side).

    Raises `requests.HTTPError` on non-2xx responses.
    """
    # Ensure we end with the correct route regardless of a trailing slash in base URL
    if not MCP_BASE_URL.endswith("/mcp/translate"):
        mcp_url = MCP_BASE_URL + "/mcp/translate"
        print("=== MCP SERVER URL ===", mcp_url)  # debug: show constructed URL
        print("=== MCP CLIENT TRANSLATE CALLED ===", req.dict())  # debug: show payload
    else:
        mcp_url = MCP_BASE_URL
    # Send request to MCP server; the server proxies to Azure Translate
    resp = requests.post(mcp_url, json=req.dict()) #dict is normalized to JSON
    resp.raise_for_status()  # raise if MCP server returned error
    return resp.json()  # return normalized JSON (dict)

def mcp_get_anomalies() -> Dict[str, Any]:
    """Fetch UEBA/ML/Security anomalies from the MCP server.

    - Builds the anomalies URL from `MCP_SERVER_URL` env.
    - Performs a GET request to `/mcp/anomalies`.
    - Returns a dict: `{ "items": [ {normalized anomaly fields} ] }`.
    """
    anomalies_url = MCP_BASE_URL + "/mcp/anomalies"  # route for anomalies
    print("=== MCP SERVER ANOMALIES URL ===", anomalies_url)  # debug: show constructed URL
    resp = requests.get(anomalies_url)
    resp.raise_for_status()  # raise on non-2xx
    return resp.json()

LOGGER = logging.getLogger(__name__)
LOG_ANALYTICS_SCOPE = "https://api.loganalytics.io/.default"




class MCPServerConnection:
    """Connector for the MCP server used by services.

    Accepts optional `azure_auth` and `mcp_config` for compatibility with existing services.
    Provides `get`, `post`, and `query_logs` helpers.
    """

    def __init__(self, azure_auth: Optional[object] = None, mcp_config: Optional[MCPServerConfig] = None):
        # Resolve base URL from env or config; `azure_auth` retained for API parity.
        env_url = os.getenv("MCP_SERVER_URL")
        if mcp_config and getattr(mcp_config, "base_url", None):
            self.base_url = mcp_config.base_url.rstrip("/")
        elif env_url:
            self.base_url = env_url.rstrip("/")
        else:
            self.base_url = MCP_BASE_URL

    def get(self, path: str) -> Dict[str, Any]:
        """Perform a GET request against the MCP server."""
        url = f"{self.base_url}/{path.lstrip('/')}"
        LOGGER.debug("MCP GET %s", url)
        resp = requests.get(url, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def post(self, path: str, json: Dict[str, Any]) -> Dict[str, Any]:
        """Perform a POST request against the MCP server with a JSON body."""
        url = f"{self.base_url}/{path.lstrip('/')}"
        LOGGER.debug("MCP POST %s body=%s", url, json)
        resp = requests.post(url, json=json, timeout=30)
        resp.raise_for_status()
        return resp.json()

    def query_logs(self, *, query: str, timespan: str = "PT1H") -> Dict[str, Any]:
        """Compatibility method used by `LogIngestionService`.

        Currently proxies to `/mcp/anomalies` endpoint which returns normalized items.
        Parameters `query` and `timespan` are accepted for signature compatibility.
        """
        resp = requests.get(f"{self.base_url}/mcp/anomalies", timeout=30)
        resp.raise_for_status()
        return resp.json()


# ===== Prompt-based MCP dispatcher and method discovery =====
def mcp_list_methods() -> Dict[str, Any]:
    """Return the MCP server OpenAPI spec to discover available endpoints.

    Uses FastAPI's auto-generated OpenAPI at `/openapi.json`.
    """
    print("=== MCP SERVER OPENAPI URL ===", MCP_BASE_URL + "/openapi.json")
    url = MCP_BASE_URL + "/openapi.json"
    resp = requests.get(url, timeout=15)
    resp.raise_for_status()
    return resp.json()

def mcp_call_by_prompt(prompt: str, *, text: str = "", to: str = "", from_lang: str = "") -> Dict[str, Any]:
    """Route to the correct MCP server method based on a natural-language prompt.

    - If prompt mentions translate or language conversion: calls `/mcp/translate` with provided text/to/from_lang.
    - If prompt mentions anomalies, UEBA, ML, or security anomalies: calls `/mcp/anomalies`.
    - Otherwise, returns available methods from `/openapi.json` for the caller to choose.

    Returns the MCP server JSON response.
    """
    lower = prompt.lower()
    base_url = MCP_BASE_URL

    try:
        if any(k in lower for k in ("translate", "translation", "language", "convert")):
            # If explicit fields aren't provided, attempt to extract from the prompt
            if not text or not to:
                text, to, from_lang = _extract_translation_from_prompt(prompt)
                if not text or not to:
                    return {
                        "error": "Missing 'text' or 'to' for translation",
                        "required": ["text", "to"],
                        "hint": "Provide a prompt like: translate \"Hello\" to French",
                    }
            payload = {"text": text, "to": to, "from_lang": from_lang}
            resp = requests.post(f"{base_url}/mcp/translate", json=payload, timeout=30)
            resp.raise_for_status()
            return resp.json()

        if any(k in lower for k in ("anomalies", "ueba", "machine learning", "ml", "security anomalies")):
            resp = requests.get(f"{base_url}/mcp/anomalies", timeout=30)
            resp.raise_for_status()
            return resp.json()

        # Fallback: return method list so caller can decide
        spec = mcp_list_methods()
        return {"message": "No direct match in prompt. Here are available methods.", "openapi": spec}
    except requests.HTTPError as exc:
        return {"error": str(exc), "status_code": getattr(exc.response, "status_code", None)}


# ===== Helpers =====
_LANG_NAME_TO_CODE = {
    "english": "en",
    "french": "fr",
    "spanish": "es",
    "german": "de",
    "italian": "it",
    "portuguese": "pt",
    "chinese": "zh",
    "japanese": "ja",
    "korean": "ko",
    "russian": "ru",
    "arabic": "ar",
    "hindi": "hi",
}

def _normalize_lang(token: str) -> str:
    t = token.strip().strip(".!,?").lower()
    if t in _LANG_NAME_TO_CODE:
        return _LANG_NAME_TO_CODE[t]
    # allow ISO codes directly (en, fr-CA, etc.)
    return t

def _extract_translation_from_prompt(prompt: str) -> Tuple[str, str, str]:
    """Attempt to extract (text, to, from_lang) from a natural-language prompt.

    Examples:
    - "translate \"Hello world\" to French"
    - "please translate 'Bonjour' to en"
    - "convert text \"hola\" into english from spanish"
    Returns (text, to, from_lang) where any item may be empty if not found.
    """
    p = prompt.strip()
    # Try quoted text first
    m = re.search(r"[\"\'“”‘’]([^\"\'“”‘’]+)[\"\'“”‘’]", p)
    extracted_text = m.group(1) if m else ""

    # Find target language following 'to' or 'into'
    m2 = re.search(r"\b(?:to|into)\s+([A-Za-z\-]+)\b", p, flags=re.IGNORECASE)
    to_token = _normalize_lang(m2.group(1)) if m2 else ""

    # Optional from language: 'from <lang>'
    m3 = re.search(r"\bfrom\s+([A-Za-z\-]+)\b", p, flags=re.IGNORECASE)
    from_token = _normalize_lang(m3.group(1)) if m3 else ""

    return extracted_text, to_token, from_token
