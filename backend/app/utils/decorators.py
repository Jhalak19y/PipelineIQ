"""
Decorators used across the pipeline engine.

This module is the direct answer to "Problem 8: Pipeline Failures" from
the project's research — production pipelines need retry, recovery,
and monitoring built in, not bolted on after something breaks.

Two decorators:
  @with_retry      - retries a failing async pipeline stage with
                      exponential backoff, instead of letting the
                      whole pipeline crash on a transient error.
  @track_stage      - times a pipeline stage and logs entry/exit,
                      giving the monitoring engine real data to work with.
"""

import asyncio
import functools
import logging
import time
from typing import Any, Callable, TypeVar

logger = logging.getLogger("pipelineiq.pipeline")

F = TypeVar("F", bound=Callable[..., Any])


def with_retry(
    max_attempts: int = 3,
    base_delay_seconds: float = 0.5,
    exceptions: tuple[type[Exception], ...] = (Exception,),
) -> Callable[[F], F]:
    """
    Retry an async function with exponential backoff.

    Used to wrap pipeline stages (file parsing, validation, AI calls)
    that may fail transiently — e.g. a temporary file lock or a
    flaky external API — without taking down the entire pipeline run.
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            last_exception: Exception | None = None
            for attempt in range(1, max_attempts + 1):
                try:
                    return await func(*args, **kwargs)
                except exceptions as exc:
                    last_exception = exc
                    if attempt == max_attempts:
                        logger.error(
                            "Stage '%s' failed after %d attempts: %s",
                            func.__name__, attempt, exc,
                        )
                        raise
                    delay = base_delay_seconds * (2 ** (attempt - 1))
                    logger.warning(
                        "Stage '%s' failed (attempt %d/%d): %s — retrying in %.1fs",
                        func.__name__, attempt, max_attempts, exc, delay,
                    )
                    await asyncio.sleep(delay)
            # Unreachable, but keeps type checkers happy
            raise last_exception  # type: ignore[misc]

        return wrapper  # type: ignore[return-value]

    return decorator


def track_stage(stage_name: str) -> Callable[[F], F]:
    """
    Logs start/end of a pipeline stage and measures duration.

    This is what feeds the "Pipeline Health Monitoring" module —
    runtime, latency, and success/failure status all originate here.
    """

    def decorator(func: F) -> F:
        @functools.wraps(func)
        async def wrapper(*args: Any, **kwargs: Any) -> Any:
            start = time.perf_counter()
            logger.info("Stage '%s' started", stage_name)
            try:
                result = await func(*args, **kwargs)
                duration_ms = (time.perf_counter() - start) * 1000
                logger.info("Stage '%s' completed in %.2fms", stage_name, duration_ms)
                return result
            except Exception as exc:
                duration_ms = (time.perf_counter() - start) * 1000
                logger.error(
                    "Stage '%s' failed after %.2fms: %s", stage_name, duration_ms, exc
                )
                raise

        return wrapper  # type: ignore[return-value]

    return decorator
