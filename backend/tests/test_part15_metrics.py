from app.observability import RequestMetrics


def test_metrics_snapshot_tracks_requests_errors_and_p95() -> None:
    metrics = RequestMetrics()
    metrics.record(10)
    metrics.record(30, error=True)
    snapshot = metrics.snapshot()
    assert snapshot["requests"] == 2
    assert snapshot["errors"] == 1
    assert snapshot["latency_p95_ms"] == 30

