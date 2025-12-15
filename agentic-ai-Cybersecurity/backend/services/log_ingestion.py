"""Services responsible for pulling diagnostic logs from Azure via MCP."""
from __future__ import annotations

from typing import Any, Dict

from ..config import ServiceConfig
from ..mcp_client import MCPServerConnection

LOG_QUERIES = {
    "anomaly": "SecurityEvent | where TimeGenerated > ago(1h)",
    "network": "AzureDiagnostics | where Category == 'NetworkSecurityGroupRuleCounter'"
}


class LogIngestionService:
    def __init__(self, config: ServiceConfig):
        self._config = config
        self._connection = MCPServerConnection(config.azure_auth, config.mcp)

    def fetch_anomaly_logs(self, timespan: str = "PT1H") -> Dict[str, Any]:
        return self._connection.query_logs(query=LOG_QUERIES["anomaly"], timespan=timespan)

    def fetch_network_logs(self, timespan: str = "PT15M") -> Dict[str, Any]:
        return self._connection.query_logs(query=LOG_QUERIES["network"], timespan=timespan)
