"""Utilities: a timing decorator, a retry decorator, and a simple logger."""
import functools
import logging
import time
from collections.abc import Callable


def get_logger(name: str = "winnow", level: int = logging.INFO) -> logging.Logger:
    log = logging.getLogger(name)
    if not log.handlers:
        h = logging.StreamHandler()
        h.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
        log.addHandler(h)
        log.setLevel(level)
    return log


def timed(fn: Callable) -> Callable:
    """Log how long a function took to run."""
    @functools.wraps(fn)
    def wrapper(*args, **kwargs):
        start = time.perf_counter()
        result = fn(*args, **kwargs)
        elapsed = time.perf_counter() - start
        get_logger().info("%s took %.3fs", fn.__name__, elapsed)
        return result
    return wrapper


def retry(times: int = 3, delay: float = 0.1, backoff: float = 2.0,
          exceptions=(Exception,)) -> Callable:
    """Retry a flaky function with exponential backoff (for e.g. network reads)."""
    def decorator(fn: Callable) -> Callable:
        @functools.wraps(fn)
        def wrapper(*args, **kwargs):
            wait = delay
            last = None
            for attempt in range(1, times + 1):
                try:
                    return fn(*args, **kwargs)
                except exceptions as exc:       # noqa: BLE001
                    last = exc
                    if attempt < times:
                        get_logger().warning(
                            "%s failed (attempt %d/%d): %s — retrying in %.2fs",
                            fn.__name__, attempt, times, exc, wait)
                        time.sleep(wait)
                        wait *= backoff
            raise last
        return wrapper
    return decorator
