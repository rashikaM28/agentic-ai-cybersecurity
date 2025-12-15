# Backend Notes

## Azure AI Anomaly Detector integration

1. Copy `.env.example` to `.env` in the repo root and set the following variables:
   - `ANOMALY_DETECTOR_ENDPOINT` (for example `https://contoso-cyber.cognitiveservices.azure.com/`).
   - `ANOMALY_DETECTOR_API_KEY` from the Azure portal.
2. Install the backend dependencies so `azure-ai-anomalydetector` is available: `pip install -r backend/requirements.txt`.
3. Restart `uvicorn` so the refreshed credentials are loaded.

When the FastAPI route `/api/anomaly-detection` receives a `series` payload the backend now forwards those time-series metrics (CPU, memory, traffic, etc.) to Azure AI Anomaly Detector. The legacy Isolation Forest/statistics pipeline still runs when no `series` data is provided, which keeps existing clients working.

### Sample request body

```json
{
  "timestamp": "2025-12-09T18:30:00Z",
  "logEntry": "autoscale-node-17",
  "userId": "secops-user",
  "series": [
    {
      "name": "cpu",
      "granularity": "minute",
      "points": [
        { "timestamp": "2025-12-09T18:00:00Z", "value": 63.1 },
        { "timestamp": "2025-12-09T18:01:00Z", "value": 61.4 },
        { "timestamp": "2025-12-09T18:02:00Z", "value": 91.0 }
      ]
    },
    {
      "name": "network",
      "granularity": "minute",
      "points": [
        { "timestamp": "2025-12-09T18:00:00Z", "value": 12.4 },
        { "timestamp": "2025-12-09T18:01:00Z", "value": 11.8 },
        { "timestamp": "2025-12-09T18:02:00Z", "value": 37.2 }
      ]
    }
  ]
}
```

Each series must provide at least 12 data points for Azure AI Anomaly Detector. If those credentials are missing or placeholders are still in `.env`, FastAPI returns HTTP 500 with an explicit error instead of silently running Azure detection.
