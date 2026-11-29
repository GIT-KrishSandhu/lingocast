import asyncio
from typing import Optional


class InFlightDeduplicator:
    """
    Prevents duplicate concurrent API requests for the identical translation payload.
    If multiple concurrent tasks request translation of the same text and language pair,
    subsequent tasks await the completion of the in-flight task instead of sending
    redundant billable requests to Google Cloud Translation.
    """

    def __init__(self):
        self._in_flight: dict[str, asyncio.Future] = {}
        self._lock = asyncio.Lock()

    async def execute_or_wait(self, cache_key: str, coro_func):
        """
        Executes coro_func if no identical request is currently in-flight.
        If another task is already executing for the same cache_key, awaits its result.
        """
        async with self._lock:
            if cache_key in self._in_flight:
                future = self._in_flight[cache_key]
                is_origin = False
            else:
                loop = asyncio.get_running_loop()
                future = loop.create_future()
                self._in_flight[cache_key] = future
                is_origin = True

        if not is_origin:
            # Await the origin task's result
            return await future

        # We are the origin task
        try:
            result = await coro_func()
            if not future.done():
                future.set_result(result)
            return result
        except BaseException as exc:
            if not future.done():
                future.set_exception(exc)
            # Retrieve the exception from future if no other tasks awaited it
            # to prevent Python from logging "Future exception was never retrieved"
            _ = future.exception()
            raise
        finally:
            async with self._lock:
                self._in_flight.pop(cache_key, None)


# Global singleton instance
deduplicator = InFlightDeduplicator()
