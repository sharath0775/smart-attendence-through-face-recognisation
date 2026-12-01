"""
Prometheus instrumentation for HTTP request counts, duration, and status codes.
Normalizes route paths via FastAPI route templates to prevent high-cardinality
labels and avoid exposing sensitive identifiers or query strings.
"""
import time

from fastapi import Request, Response
from prometheus_client import CONTENT_TYPE_LATEST, Counter, Histogram, generate_latest

HTTP_REQUESTS_TOTAL = Counter(
    "http_requests_total",
    "Total HTTP requests handled by the Smart Attendance API",
    ["method", "endpoint", "status_code"],
)

HTTP_REQUEST_DURATION_SECONDS = Histogram(
    "http_request_duration_seconds",
    "HTTP request duration in seconds",
    ["method", "endpoint"],
    buckets=(0.005, 0.01, 0.025, 0.05, 0.1, 0.25, 0.5, 1.0, 2.5, 5.0, 10.0),
)


def _normalized_endpoint(request: Request) -> str:
    """Return the matched route template (e.g. /api/students/{student_id}) or /unmatched."""
    route = request.scope.get("route")
    path = getattr(route, "path", None)
    return path if isinstance(path, str) and path else "/unmatched"


async def metrics_middleware(request: Request, call_next):
    """Record HTTP request count, status code, and latency without recording /metrics scrapes."""
    if request.url.path == "/metrics":
        return await call_next(request)

    method = request.method.upper()
    start = time.perf_counter()
    status_code = "500"
    try:
        response = await call_next(request)
        status_code = str(response.status_code)
        return response
    finally:
        elapsed = time.perf_counter() - start
        endpoint = _normalized_endpoint(request)
        HTTP_REQUESTS_TOTAL.labels(method=method, endpoint=endpoint, status_code=status_code).inc()
        HTTP_REQUEST_DURATION_SECONDS.labels(method=method, endpoint=endpoint).observe(elapsed)


def metrics_response() -> Response:
    """Render all Prometheus metrics in text exposition format."""
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)
