############# Server Side Commands ##########
 .\.venv\Scripts\Activate.ps1
python -m uvicorn backend.app:app --reload --port 8001
uvicorn backend.mcp_server:app --reload --port 8000
