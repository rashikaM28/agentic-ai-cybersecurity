# Agent Prompt & Instruction Guidelines

This document captures industry-aligned guidance for crafting prompts and instruction payloads fed into the Microsoft Agent Framework, AzureChatClient, and downstream orchestration layers.

## 1. Authoring Principles
- **Clarity over brevity:** Spell out the agent role, data domain, and required outputs so deterministic agents stay grounded in verifiable facts.
- **Actionable tone:** Instruct agents to produce structured, prescriptive responses (e.g., numbered remediation steps, quantified risk scores) rather than open-ended speculation.
- **Evidence-first:** Require that every assertion maps to source telemetry (log name, metric key, timestamp) to maintain auditability.
- **Guardrails:** Include non-goal clauses ("do not modify configuration", "never fabricate missing metrics") to reduce hallucinations.

## 2. Azure-Specific Expectations
- Reference the exact Azure resource or service (Sentinel UEBA, NSG rule counters, Firewall Policy) plus any relevant subscription/region metadata.
- Mention compliance anchors (e.g., CIS, NIST) when asking for security posture so agents respond with industry benchmarks.
- Remind agents that MCP-provided diagnostics are authoritative; if data is missing, they must return "insufficient evidence" instead of guesses.

## 3. Concurrent Workflow Alignment
- Provide consistent payload metadata (metricKey, timestamp windows) for both anomaly and network agents to ensure comparable scoring windows.
- When requesting dual execution, clearly state whether the caller expects independent findings or a merged executive summary.
- Encourage agents to surface "confidence" or "data coverage" percentages so the orchestrator can decide whether to trigger follow-up data pulls.

## 4. Prompt Template Skeleton
```
Role: <Azure service expert persona>
Context:
  - Data Source: <logs/metrics + timeframe>
  - Objective: <detection / validation / triage>
Constraints:
  - Cite metric names and timestamps.
  - If evidence missing, reply with "insufficient data" and request follow-up query.
Outputs:
  1. Findings
  2. Risks / Impact
  3. Recommended Actions (w/ SLA)
```

## 5. Validation Checklist
- ✅ Does the prompt identify the MCP query or log table driving the analysis?
- ✅ Are success criteria measurable (e.g., "flag anomalies above 0.7 score")?
- ✅ Are forbidden operations explicitly stated?
- ✅ Is there guidance for partial or missing data handling?

> Store all future prompt snippets in this file (or link to it) to maintain a single source of truth for agent instructions.
