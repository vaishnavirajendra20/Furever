import sqlite3

from app.observability import RequestMetrics
from scripts.database_snapshot import backup, restore


def test_metrics_snapshot_tracks_requests_errors_and_p95() -> None:
    metrics = RequestMetrics()
    metrics.record(10)
    metrics.record(30, error=True)
    snapshot = metrics.snapshot()
    assert snapshot["requests"] == 2
    assert snapshot["errors"] == 1
    assert snapshot["latency_p95_ms"] == 30


def test_sqlite_backup_restore_round_trip(tmp_path) -> None:  # noqa: ANN001
    source = tmp_path / "source.db"
    snapshot = tmp_path / "snapshot.db"
    restored = tmp_path / "restored.db"
    with sqlite3.connect(source) as db:
        db.execute("create table records (id integer primary key, value text not null)")
        db.execute("insert into records(value) values ('preserved')")
    backup(source, snapshot)
    restore(snapshot, restored, confirmed=True)
    with sqlite3.connect(restored) as db:
        assert db.execute("select value from records").fetchone() == ("preserved",)

