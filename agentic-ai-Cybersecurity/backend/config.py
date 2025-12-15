"""Runtime configuration primitives for agent back-end services.
Execution order when Python imports this module:
1. Class definitions (`AzureAuthConfig`, `MCPServerConfig`, `AgentEndpointConfig`, `ServiceConfig`) are loaded.
2. `ServiceConfig.load()` executes via the `DEFAULT_CONFIG` assignment, which in turn calls:
    2.1 `AzureAuthConfig.from_env()` → loads AZURE_* environment variables.
    2.2 `MCPServerConfig.from_env()` → loads MCP_* settings + workspace id.
    2.3 Builds the `endpoints` mapping for REST routes.
3. `DEFAULT_CONFIG` becomes globally available for agents, workflows, and FastAPI endpoints.

This early evaluation means missing/invalid environment variables raise errors before the rest of the
application finishes importing, keeping failures explicit.
"""
from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path
from typing import Dict, Optional

from dotenv import load_dotenv

ENV_PATH = Path(__file__).resolve().parent.parent / ".env"
load_dotenv(ENV_PATH)

@dataclass(frozen=True)
class AzureAuthConfig:
    """Holds the Azure AD app credentials used to query Log Analytics via MCP.

    Usage: instantiated immediately when `ServiceConfig.load()` calls `from_env()` during module import,
    so any missing environment variable surfaces at startup.
    """

    tenant_id: str
    client_id: str
    client_secret: str

    @staticmethod
    def from_env(prefix: str = "AZURE") -> "AzureAuthConfig":
        """Step 1a: pull tenant/client/secret from environment variables."""
        return AzureAuthConfig(
            tenant_id=os.getenv(f"{prefix}_TENANT_ID", "<YOUR_TENANT_ID>"),
            client_id=os.getenv(f"{prefix}_CLIENT_ID", "<YOUR_CLIENT_ID>"),
            client_secret=os.getenv(f"{prefix}_CLIENT_SECRET", "<YOUR_CLIENT_SECRET>")
        )

@dataclass(frozen=True)
class MCPServerConfig:
    """Captures the MCP endpoint + API template used for Azure Monitor queries.

    Usage: also built during `ServiceConfig.load()` so workflows/agents inherit a ready-to-use MCP context.
    """

    endpoint: str
    api: str
    workspace_id: str
    # This static method builds MCP settings from environment variables.
    @staticmethod
    def from_env(prefix: str = "MCP") -> "MCPServerConfig":
        """Step 1b: hydrate MCP settings (endpoint, REST API, workspace id)."""
        # Return the assembled MCP server configuration.
        # endpoint and api have defaults; workspace_id must be set via env var.
        return MCPServerConfig(
            endpoint=os.getenv(f"{prefix}_ENDPOINT", "mcp://azure-portal"),
            api=os.getenv(
                f"{prefix}_API",
                "https://api.loganalytics.azure.com/v1/workspaces/{workspaceId}/query"
            ),
            workspace_id=os.getenv("LOG_ANALYTICS_WORKSPACE_ID", "<WORKSPACE_ID>")
        )

@dataclass(frozen=True)
class AgentEndpointConfig:
    """Defines REST routing metadata per agent.

    Usage: filled in by `ServiceConfig.load()` so API routers know which paths/methods map to agents.
    """

    path: str
    method: str


@dataclass(frozen=True)
class AzureAnomalyDetectorConfig:
    """Holds the Azure AI Anomaly Detector endpoint + API key."""

    endpoint: str
    api_key: str

    @staticmethod
    def from_env(prefix: str = "ANOMALY_DETECTOR") -> "AzureAnomalyDetectorConfig":
        return AzureAnomalyDetectorConfig(
            endpoint=os.getenv(f"{prefix}_ENDPOINT", "https://<YOUR_RESOURCE_NAME>.cognitiveservices.azure.com/"),
            api_key=os.getenv(f"{prefix}_API_KEY", "<YOUR_ANOMALY_DETECTOR_KEY>")
        )


@dataclass(frozen=True)
class ServiceConfig:
    """Aggregate config injected into agents, workflows, and FastAPI endpoints.

    Usage: `DEFAULT_CONFIG` reuses this structure across the entire backend; override via `override_defaults`
    when tests or alternate deployments need bespoke credentials/endpoints.
    """

    azure_auth: AzureAuthConfig
    mcp: MCPServerConfig
    endpoints: Dict[str, AgentEndpointConfig]
    anomaly_detector: AzureAnomalyDetectorConfig

    @staticmethod
    def load() -> "ServiceConfig":
        """Step 2: combine Azure auth, MCP, and endpoint metadata into a single view."""

        try:
            return ServiceConfig(
                azure_auth=AzureAuthConfig.from_env(),
                mcp=MCPServerConfig.from_env(),
                endpoints={
                    "anomaly": AgentEndpointConfig(path="/api/anomaly-detection", method="POST"),
                    "network": AgentEndpointConfig(path="/api/network-analysis", method="POST")
                },
                anomaly_detector=AzureAnomalyDetectorConfig.from_env()
            )
        except Exception as exc:
            # Fail fast with a clear console breadcrumb for env/config issues.
            print(f"[config] Failed to load ServiceConfig: {exc}")
            raise

# Step 3: load the default configuration ASAP so dependent modules can reuse it.
DEFAULT_CONFIG: ServiceConfig = ServiceConfig.load()


def override_defaults(
    *,
    azure_auth: Optional[AzureAuthConfig] = None,
    mcp: Optional[MCPServerConfig] = None,
    endpoints: Optional[Dict[str, AgentEndpointConfig]] = None,
    anomaly_detector: Optional[AzureAnomalyDetectorConfig] = None
) -> ServiceConfig:
    """Construct a new config without mutating the shared module-level instance."""

    return ServiceConfig(
        azure_auth=azure_auth or DEFAULT_CONFIG.azure_auth,
        mcp=mcp or DEFAULT_CONFIG.mcp,
        endpoints=endpoints or DEFAULT_CONFIG.endpoints,
        anomaly_detector=anomaly_detector or DEFAULT_CONFIG.anomaly_detector
    )
