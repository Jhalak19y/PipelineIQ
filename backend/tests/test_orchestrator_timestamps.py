"""
Regression test for the naive/timezone-aware datetime bug.

PostgreSQL's plain DateTime columns are timezone-naive. Mixing a
timezone-aware datetime into a naive column raises a DataError at
the asyncpg driver level — a failure mode SQLite silently allows,
which is exactly why this bug shipped initially and was only caught
when testing against real Postgres.
"""

from datetime import datetime

from app.services.pipeline_orchestrator import _utc_now_naive


def test_utc_now_naive_has_no_tzinfo():
    result = _utc_now_naive()
    assert result.tzinfo is None


def test_utc_now_naive_is_close_to_actual_utc_time():
    before = datetime.utcnow()
    result = _utc_now_naive()
    after = datetime.utcnow()
    assert before <= result <= after
