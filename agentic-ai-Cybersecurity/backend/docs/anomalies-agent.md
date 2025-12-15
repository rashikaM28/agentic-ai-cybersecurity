**Planning implementation with Log Analytics**

Alright, I’m thinking about a step-by-step plan using Log Analytics methods. Since no search results were involved, no citations are needed — I’ll keep it to clear steps. Sundeep might need structured guidance: create the workspace, enable diagnostics, work with KQL, and use Python for fetching logs via the Azure Monitor Logs API. Then, we transform them into an Anomaly Detector payload, call the detector, and return the response. I’ll also touch on security notes while leaving out unneeded details like sample launch.json. Let’s break it down.
# End-to-end anomalies detection agent with log analytics

You’re aiming for a clean, agentic pipeline: ingest metrics into Log Analytics, query with KQL, transform to time-series, and feed the Azure Anomaly Detector. Here’s a step-by-step, implementation-first guide you can drop into your repo. It’s modular, testable, and keeps each concern isolated.

---

## Architecture overview

- **Ingestion:** Azure Monitor → Log Analytics Workspace
- **Query:** KQL via Azure Monitor Logs API
- **Transform:** Rows → time-series payload
- **Detect:** Call Azure Anomaly Detector API
- **Respond:** Normalize output to AgentResponse
- **Operate:** Schedule, alerting, observability

---

## Step 1: Provision log analytics and wire up diagnostics

- **Create workspace:** Log Analytics Workspace in your subscription and region.
- **Connect resource telemetry:**
  - **VMs/AKS/Arc:** Install Azure Monitor Agent (AMA) and choose data collection rules.
  - **PaaS services:** Enable Diagnostic Settings to send logs/metrics to the workspace.
  - **Apps:** Use Application Insights SDK; optionally link to workspace.
- **Verify data flow:**
  - **Workspace → Logs:** check tables like Perf, AzureDiagnostics, AppTraces.
  - **Latency:** expect 1–5 minutes for metrics, longer for certain logs.

---

## Step 2: Craft KQL to produce time-series for a single metric

- **CPU usage (VMs / Perf table):**
  - **Goal:** timestamp + numeric value, evenly binned.

```kql
Perf
| where ObjectName == "Processor" and CounterName == "% Processor Time"
| where InstanceName == "_Total"
| summarize value=avg(CounterValue) by bin(TimeGenerated, 5m)
| project timestamp=TimeGenerated, value
| order by timestamp asc
```

- **Network bytes (AzureDiagnostics, example for storage):**
```kql
AzureDiagnostics
| where ResourceType == "STORAGE"
| summarize value=sum(RequestSize_s) by bin(TimeGenerated, 5m)
| project timestamp=TimeGenerated, value
| order by timestamp asc
```

- **Tips:**
  - **Consistent binning:** use bin(TimeGenerated, Xm) to match detector granularity.
  - **Null safety:** filter out nulls before projecting.

---

## Step 3: Call the logs API from your agent to fetch KQL results

- **Prereqs:**
  - **Azure AD app registration:** client_id, tenant_id, client_secret.
  - **Workspace ID:** the GUID for your Log Analytics workspace.
  - **Scope:** `https://api.loganalytics.io/.default`.

- **Python: OAuth token + KQL query (minimal, no SDK).**

```python
import os
import time
import requests

AZ_TENANT = os.getenv("AZURE_TENANT_ID")
AZ_CLIENT = os.getenv("AZURE_CLIENT_ID")
AZ_SECRET = os.getenv("AZURE_CLIENT_SECRET")
LA_WORKSPACE = os.getenv("LOG_ANALYTICS_WORKSPACE_ID")

def get_token(scope: str) -> str:
    resp = requests.post(
        f"https://login.microsoftonline.com/{AZ_TENANT}/oauth2/v2.0/token",
        data={
            "client_id": AZ_CLIENT,
            "client_secret": AZ_SECRET,
            "scope": scope,
            "grant_type": "client_credentials",
        },
        timeout=30,
    )
    resp.raise_for_status()
    return resp.json()["access_token"]

def run_kql(query: str):
    token = get_token("https://api.loganalytics.io/.default")
    headers = {"Authorization": f"Bearer {token}"}
    body = {"query": query}
    resp = requests.post(
        f"https://api.loganalytics.io/v1/workspaces/{LA_WORKSPACE}/query",
        json=body,
        headers=headers,
        timeout=60,
    )
    resp.raise_for_status()
    return resp.json()

def kql_cpu_series(minutes: int = 180, bin_size: str = "5m"):
    # Bounding window to control payload size
    query = f"""
    Perf
    | where TimeGenerated > ago({minutes}m)
    | where ObjectName == "Processor" and CounterName == "% Processor Time"
    | where InstanceName == "_Total"
    | summarize value=avg(CounterValue) by bin(TimeGenerated, {bin_size})
    | project timestamp=TimeGenerated, value
    | order by timestamp asc
    """
    return run_kql(query)
```

---

## Step 4: Transform KQL results into detector-ready series

- **Goal:** List of { timestamp, value } dictionaries; ISO 8601 timestamps; clean numeric values.

```python
from datetime import datetime

def rows_to_series(kql_result: dict):
    # Expecting a single table with columns ["timestamp", "value"]
    tables = kql_result.get("tables", [])
    if not tables:
        return []
    cols = tables[0]["columns"]
    rows = tables[0]["rows"]
    # Column index mapping
    idx_ts = next(i for i, c in enumerate(cols) if c["name"].lower() == "timestamp")
    idx_val = next(i for i, c in enumerate(cols) if c["name"].lower() == "value")

    series = []
    for r in rows:
        ts = r[idx_ts]
        val = r[idx_val]
        if val is None:
            continue
        # Ensure ISO 8601 Z format
        ts_iso = ts if isinstance(ts, str) else datetime.fromisoformat(ts).isoformat() + "Z"
        series.append({"timestamp": ts_iso, "value": float(val)})
    return series
```

---

## Step 5: Call the anomaly detector API with the series

- **Prereqs:**
  - **Endpoint:** `ANOMALY_DETECTOR_ENDPOINT` (e.g., https://<region>.api.cognitive.microsoft.com)
  - **Key:** `ANOMALY_DETECTOR_API_KEY`
  - **Granularity:** match your binning (minutely, hourly, daily)

```python
def detect_univariate(series: list, granularity: str = "minutely"):
    endpoint = os.getenv("ANOMALY_DETECTOR_ENDPOINT")
    api_key = os.getenv("ANOMALY_DETECTOR_API_KEY")
    headers = {
        "Content-Type": "application/json",
        "Ocp-Apim-Subscription-Key": api_key,
    }
    payload = {
        "series": series,
        "granularity": granularity,
        # Optional: "maxAnomalyRatio": 0.25, "sensitivity": 95
    }
    url = f"{endpoint}/anomalydetector/v1.1/timeseries/entire/detect"
    resp = requests.post(url, json=payload, headers=headers, timeout=60)
    resp.raise_for_status()
    return resp.json()
```

---

## Step 6: Wrap results in a clean agent response

- **Normalize output:** compute severity, count anomalies, and return a consistent structure.

```python
class AgentResponse(dict):
    def __init__(self, anomalyScore, isAnomaly, details, extras=None):
        super().__init__(
            anomalyScore=anomalyScore,
            isAnomaly=isAnomaly,
            details=details,
            extras=extras or {},
        )

def summarize_detection(result: dict) -> AgentResponse:
    # Result keys: isAnomaly[], expectedValues[], upperMargins[], lowerMargins[], severity?
    anomalies = result.get("isAnomaly", []) or []
    anomaly_count = sum(1 for a in anomalies if a)
    severity = result.get("severity", 0.0) or 0.0  # not always present
    max_upper = max(result.get("upperMargins", [0.0]) or [0.0])
    max_lower = max(result.get("lowerMargins", [0.0]) or [0.0])
    is_anomaly = anomaly_count > 0 or severity > 0.5
    details = (
        f"Detected {anomaly_count} anomalies. "
        f"Max bounds (upper={max_upper:.3f}, lower={max_lower:.3f}). "
        f"Severity={severity:.3f}."
    )
    return AgentResponse(
        anomalyScore=float(severity),
        isAnomaly=bool(is_anomaly),
        details=details,
        extras={"raw": result},
    )
```

---

## Step 7: Combine steps in the agent’s run method

```python
def run(self, payload: dict) -> AgentResponse:
    # 1) Fetch series from Log Analytics
    minutes = payload.get("windowMinutes", 180)
    bin_size = payload.get("bin", "5m")
    kql = kql_cpu_series(minutes=minutes, bin_size=bin_size)
    series = rows_to_series(kql)
    if not series:
        return AgentResponse(0.0, False, "No series from Log Analytics", extras={})

    # 2) Match granularity to bin size
    granularity_map = {"1m": "minutely", "5m": "minutely", "15m": "minutely", "1h": "hourly", "1d": "daily"}
    granularity = granularity_map.get(bin_size, "minutely")

    # 3) Detect anomalies
    result = detect_univariate(series, granularity=granularity)

    # 4) Summarize
    response = summarize_detection(result)
    response["extras"].update({
        "seriesCount": len(series),
        "granularity": granularity,
        "bin": bin_size,
        "metric": "CPUPercent",
    })
    return response
```

---

## Step 8: Operational concerns and reliability

- **Authentication rotation:**
  - **Use managed identities** on Azure hosts (VM/AKS/App Service) to avoid secrets; fetch tokens via IMDS.
- **Rate limiting and chunking:**
  - **Cap window** size and binning to keep payloads under detector limits.
- **Retry/backoff:**
  - **Implement exponential backoff** on 429/5xx for both Logs API and Detector API.
- **Observability:**
  - **Log KQL duration**, row counts, and detector latency.
  - **Record anomaly events** to App Insights for dashboards.
- **Scheduling:**
  - **Azure Functions Timer** or **Logic Apps** to run every 5–15 minutes.
- **Alerting:**
  - **If isAnomaly:** push to Action Group (email/SMS/webhook) or Teams via webhook.

---

## Step 9: Configuration matrix (env-first)

- **Credentials:**
  - **AZURE_TENANT_ID**, **AZURE_CLIENT_ID**, **AZURE_CLIENT_SECRET**
  - **LOG_ANALYTICS_WORKSPACE_ID**
  - **ANOMALY_DETECTOR_ENDPOINT**, **ANOMALY_DETECTOR_API_KEY**
- **Tuning:**
  - **windowMinutes**, **bin** (e.g., 5m, 15m, 1h)
  - **sensitivity**, **maxAnomalyRatio** (optional in detector payload)
- **Targets:**
  - **Metric selection:** swap KQL for different tables/metrics; keep transform constant.

---

## Step 10: Swap-in variants for other metrics

- **Disk queue length (Perf):**
```kql
Perf
| where ObjectName == "PhysicalDisk" and CounterName == "Avg. Disk Queue Length"
| summarize value=avg(CounterValue) by bin(TimeGenerated, 5m)
| project timestamp=TimeGenerated, value
| order by timestamp asc
```

- **App Insights request duration:**
```kql
requests
| where timestamp > ago(180m)
| summarize value=avg(duration) by bin(timestamp, 5m)
| project timestamp, value
| order by timestamp asc
```

---

If you want, I can adapt this to your exact workspace tables and produce a color-coded comparison matrix of KQL templates (CPU, memory, network, requests) with expected granularity and payload size—so you can swap metrics without touching the agent orchestration.
