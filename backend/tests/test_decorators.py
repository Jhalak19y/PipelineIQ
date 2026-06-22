"""
Unit tests for the @with_retry decorator — proves the pipeline
actually recovers from transient failures instead of crashing,
which is the core resilience claim of the project.
"""

import pytest

from app.utils.decorators import with_retry


@pytest.mark.asyncio
async def test_retry_succeeds_after_transient_failures():
    attempts = {"count": 0}

    @with_retry(max_attempts=3, base_delay_seconds=0.01)
    async def flaky_stage():
        attempts["count"] += 1
        if attempts["count"] < 3:
            raise ConnectionError("simulated transient failure")
        return "success"

    result = await flaky_stage()

    assert result == "success"
    assert attempts["count"] == 3


@pytest.mark.asyncio
async def test_retry_raises_after_exhausting_attempts():
    @with_retry(max_attempts=2, base_delay_seconds=0.01)
    async def always_fails():
        raise ValueError("permanent failure")

    with pytest.raises(ValueError, match="permanent failure"):
        await always_fails()


@pytest.mark.asyncio
async def test_retry_does_not_retry_unlisted_exceptions():
    attempts = {"count": 0}

    @with_retry(max_attempts=3, base_delay_seconds=0.01, exceptions=(ConnectionError,))
    async def wrong_error_type():
        attempts["count"] += 1
        raise ValueError("not a connection error")

    with pytest.raises(ValueError):
        await wrong_error_type()

    assert attempts["count"] == 1  # should not have retried
