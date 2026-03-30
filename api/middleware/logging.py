"""Request logging middleware placeholder."""

import logging
import time

from fastapi import Request

logger = logging.getLogger("tlaloc.api")


async def log_request(request: Request, call_next):
    """Log request method, path and processing time."""
    start = time.perf_counter()
    response = await call_next(request)
    duration_ms = (time.perf_counter() - start) * 1000
    logger.info("%s %s %.2fms", request.method, request.url.path, duration_ms)
    return response
