"""GET /metrics — Prometheus-format metrics endpoint."""

from __future__ import annotations

import time
from typing import Any

import structlog
from fastapi import APIRouter
from fastapi.responses import PlainTextResponse

logger = structlog.get_logger(__name__)
router = APIRouter(tags=["metrics"])


# ── In-memory metric collectors ───────────────────────────────────────────

class MetricsCollector:
    """Lightweight in-memory metrics collector for Prometheus export."""

    def __init__(self) -> None:
        self._counters: dict[str, float] = {}
        self._gauges: dict[str, float] = {}
        self._histograms: dict[str, list[float]] = {}
        self._start_time = time.time()

    def inc(self, name: str, value: float = 1.0, labels: dict[str, str] | None = None) -> None:
        """Increment a counter."""
        key = self._make_key(name, labels)
        self._counters[key] = self._counters.get(key, 0.0) + value

    def set_gauge(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        """Set a gauge value."""
        key = self._make_key(name, labels)
        self._gauges[key] = value

    def observe(self, name: str, value: float, labels: dict[str, str] | None = None) -> None:
        """Observe a value for a histogram."""
        key = self._make_key(name, labels)
        if key not in self._histograms:
            self._histograms[key] = []
        self._histograms[key].append(value)

    @staticmethod
    def _make_key(name: str, labels: dict[str, str] | None) -> str:
        if not labels:
            return name
        label_str = ",".join(f'{k}="{v}"' for k, v in sorted(labels.items()))
        return f"{name}{{{label_str}}}"

    def render(self) -> str:
        """Render all metrics in Prometheus exposition format."""
        lines: list[str] = []
        now = time.time()

        # Process info
        lines.append("# HELP swarmmind_up Whether the SwarmMind service is up")
        lines.append("# TYPE swarmmind_up gauge")
        lines.append("swarmmind_up 1")

        lines.append("# HELP swarmmind_uptime_seconds Service uptime in seconds")
        lines.append("# TYPE swarmmind_uptime_seconds gauge")
        lines.append(f"swarmmind_uptime_seconds {now - self._start_time:.0f}")

        # Counters
        if self._counters:
            lines.append("")
            lines.append("# HELP swarmmind_requests_total Total request count")
            lines.append("# TYPE swarmmind_requests_total counter")
            for key, value in sorted(self._counters.items()):
                lines.append(f"swarmmind_{key} {value}")

        # Gauges
        if self._gauges:
            lines.append("")
            lines.append("# HELP swarmmind_gauge Gauge metrics")
            lines.append("# TYPE swarmmind_gauge gauge")
            for key, value in sorted(self._gauges.items()):
                lines.append(f"swarmmind_{key} {value}")

        # Histograms (simplified: count and sum; their ratio is the average)
        if self._histograms:
            lines.append("")
            lines.append("# HELP swarmmind_histogram Histogram metrics")
            lines.append("# TYPE swarmmind_histogram summary")
            for key, values in sorted(self._histograms.items()):
                count = len(values)
                total = sum(values)
                name, brace, labels = key.partition("{")  # the suffix goes before the labels
                lines.append(f"swarmmind_{name}_count{brace}{labels} {count}")
                lines.append(f"swarmmind_{name}_sum{brace}{labels} {total}")

        return "\n".join(lines) + "\n"


# Module-level singleton
_collector = MetricsCollector()


def get_metrics_collector() -> MetricsCollector:
    return _collector


@router.get("/metrics", response_class=PlainTextResponse)
async def metrics() -> PlainTextResponse:
    """Expose Prometheus-format metrics.

    Returns metrics in OpenMetrics/Prometheus exposition format including:
    - Request counts by endpoint
    - Response latencies
    - Active simulations count
    - Query processing scores
    - System health indicators
    """
    collector = get_metrics_collector()
    return PlainTextResponse(
        content=collector.render(),
        media_type="text/plain; version=0.0.4; charset=utf-8",
    )
