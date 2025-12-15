# Module Boot Sequence

This note explains the order in which modules execute when the FastAPI service starts (e.g., `uvicorn backend.app:app --reload`).

## Which file runs first?
- Python begins by importing `backend.app` because that is the entry point passed to Uvicorn.
- During that import, the very first *side effects* come from the Agent Framework dependency chain:
  1. `backend.app` imports `backend.agent_framework`.
  2. `backend.agent_framework.workflow` imports `backend.workflows.concurrent_stage`.
  3. `backend.workflows.concurrent_stage` imports `backend.config` and references `ServiceConfig`.
  4. When `backend.config` is imported, it immediately executes `DEFAULT_CONFIG = ServiceConfig.load()`, so **`config.py` is the first module that executes significant logic** (loading environment variables, building config objects).

Only after those imports complete does `backend.app` continue executing its own module-level code (instantiating agents, loading prompts, wiring workflows, and registering endpoints).

## Sequence Diagram
```mermaid
sequenceDiagram
    autonumber
    participant U as uvicorn
    participant App as backend.app
    participant AF as agent_framework.__init__
    participant WF as agent_framework.workflow
    participant CS as workflows.concurrent_stage
    participant CFG as config
    participant PL as prompt_loader
    participant AG as agents.*

    U->>App: import backend.app
    App->>AF: from .agent_framework import ...
    AF->>WF: import workflow
    WF->>CS: from ..workflows.concurrent_stage import ...
    CS->>CFG: from ..config import ServiceConfig
    CFG->>CFG: DEFAULT_CONFIG = ServiceConfig.load()
    CS-->>WF: ConcurrentWorkflowFramework ready
    WF-->>AF: AgentWorkflowBuilder ready
    App->>PL: from .prompt_loader import load_agent_instructions
    PL->>PL: Parse YAML instructions
    App->>AG: from .agents.* import concrete agents
    App-->>U: FastAPI app object created
```

## Takeaways
- `config.py` is the first module that actually executes logic (reading env vars and constructing `DEFAULT_CONFIG`).
- Any invalid or placeholder Azure credentials will surface during this early import stage.
- Keeping module-level side effects minimal elsewhere helps avoid circular imports and makes the boot sequence predictable.
