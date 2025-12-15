from __future__ import annotations

# This module centralizes OpenTelemetry tracing setup for the workspace.
# It configures a TracerProvider, exporter (OTLP if configured, else console),
# and instruments both FastAPI and the requests library to create distributed traces
# across services (backend → MCP server → Azure). It also adds optional logging
# correlation so logs include trace/span identifiers.

import os
import logging
from typing import Optional

# Core OpenTelemetry tracing APIs and SDK bits used to emit spans.
from opentelemetry import trace
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.trace import TracerProvider
from opentelemetry.sdk.trace.export import BatchSpanProcessor, ConsoleSpanExporter

# HTTP OTLP exporter (works with collectors and many vendors over port 4318 by default).
from opentelemetry.exporter.otlp.proto.http.trace_exporter import OTLPSpanExporter

# Auto-instrumentation helpers for FastAPI (server) and requests (client HTTP).
from opentelemetry.instrumentation.fastapi import FastAPIInstrumentor
from opentelemetry.instrumentation.requests import RequestsInstrumentor

# Propagation: keep defaults (W3C tracecontext) unless overridden via OTEL_PROPAGATORS.
from opentelemetry.propagate import set_global_textmap  # optional; defaults usually suffice


def _setup_provider(service_name: str) -> TracerProvider:
    """Create and register a TracerProvider with reasonable defaults.

    - Resource attributes make spans searchable per service and environment.
    - Exporter is chosen by env: OTLP when `OTEL_EXPORTER_OTLP_ENDPOINT` is set,
      otherwise Console exporter prints spans to stdout (great for local dev).
    - BatchSpanProcessor buffers/exports spans efficiently.
    """
    # Describe the process that emits spans (service name, version, environment).
    resource = Resource.create({
        "service.name": service_name,
        "service.version": os.getenv("APP_VERSION", "dev"),
        "deployment.environment": os.getenv("ENVIRONMENT", "dev"),
    })

    provider = TracerProvider(resource=resource)

    # Prefer OTLP if endpoint is configured; otherwise log to console for local dev.
    # Example: OTEL_EXPORTER_OTLP_ENDPOINT=http://localhost:4318
    otlp_endpoint = os.getenv("OTEL_EXPORTER_OTLP_ENDPOINT")
    if otlp_endpoint:
        exporter = OTLPSpanExporter(endpoint=otlp_endpoint.rstrip("/") + "/v1/traces")
    else:
        exporter = ConsoleSpanExporter()

    # Use batch processor for better performance over simple/always export.
    processor = BatchSpanProcessor(exporter)
    provider.add_span_processor(processor)

    # Make this provider the global one used by the app.
    trace.set_tracer_provider(provider)
    # Use default global propagator (tracecontext) unless overridden via env `OTEL_PROPAGATORS`.
    # If you need a specific propagator, set OTEL_PROPAGATORS=tracecontext,baggage or similar.
    return provider


def setup_tracing(service_name: str, app=None) -> None:
    """Initialize OpenTelemetry tracing for a process and optionally a FastAPI app.

    What this does:
    - Ensure a TracerProvider is configured (idempotent).
    - Auto-instrument outgoing HTTP calls via `requests` to capture client spans and
      propagate trace context to downstream services.
    - If a `FastAPI` instance is provided, instrument server middleware to create
      spans for incoming requests and link them to downstream calls.
    """
    # Idempotent init: if a TracerProvider isn't registered yet, set one up.
    if not isinstance(trace.get_tracer_provider(), TracerProvider):
        _setup_provider(service_name)

    # Instrument outgoing HTTP requests (MCP calls, Azure, etc.)
    RequestsInstrumentor().instrument()

    # Instrument FastAPI server if app is given
    if app is not None:
        try:
            FastAPIInstrumentor.instrument_app(app)
        except Exception as exc:
            logging.getLogger(__name__).warning("FastAPI instrumentation failed: %s", exc)


def inject_trace_ids_into_logs() -> None:
    """Optional: enrich stdlib logging records with trace/span identifiers.

    After calling this, you can reference `%(trace_id)s` and `%(span_id)s` in
    your logging format to correlate logs with traces (e.g., in a SIEM or APM).
    """
    from opentelemetry.trace import get_current_span

    class TraceContextFilter(logging.Filter):
        def filter(self, record: logging.LogRecord) -> bool:
            # Resolve the active span from current context, if any.
            span = get_current_span()
            ctx = span.get_span_context() if span is not None else None
            # Populate fields with hex-encoded ids or '-' when not available.
            record.trace_id = (format(ctx.trace_id, "032x") if ctx and ctx.is_valid else "-")
            record.span_id = (format(ctx.span_id, "016x") if ctx and ctx.is_valid else "-")
            return True

    # Attach filter to the root logger so all records inherit the fields.
    logging.getLogger().addFilter(TraceContextFilter())