"""Admission control: the policy layer this project adds in front of the engine.

Two policies share one bounded queue:

* count: at most `max_active` requests in flight.
* token: additionally, the sum of reservations (prompt tokens + max output tokens) of
  in-flight requests may not exceed `token_budget`.

A reservation is a conservative upper bound, not KV allocation: vLLM allocates blocks as
tokens are produced, shares cached prefix blocks, and frees early on EOS.

Fairness: the queue is FIFO. A later request that fits may bypass a blocked head, but only
until the head has waited `aging_seconds`; after that nothing overtakes it, so capacity
drains until it fits. This bounds starvation of long requests.
"""

from __future__ import annotations

import asyncio
import time
from collections.abc import Callable
from dataclasses import dataclass, field


class AdmissionError(Exception):
    status = 429
    code = "overloaded"


class QueueFull(AdmissionError):
    code = "queue_full"


class QueueTimeout(AdmissionError):
    status = 503
    code = "queue_timeout"


class TooLarge(AdmissionError):
    status = 400
    code = "exceeds_token_budget"


@dataclass(eq=False)
class Permit:
    cost: int
    queue_wait: float
    _controller: AdmissionController = field(repr=False)
    _released: bool = False

    def release(self) -> None:
        """Idempotent: a double release can never create phantom capacity."""
        if not self._released:
            self._released = True
            self._controller._release(self.cost)


@dataclass(eq=False)
class _Waiter:
    cost: int
    enqueued: float
    future: asyncio.Future[Permit]


class AdmissionController:
    def __init__(
        self,
        policy: str,
        max_active: int,
        token_budget: int,
        max_queue: int,
        aging_seconds: float = 2.0,
        clock: Callable[[], float] = time.monotonic,
    ) -> None:
        self.policy = policy
        self.max_active = max_active
        self.token_budget = token_budget
        self.max_queue = max_queue
        self.aging_seconds = aging_seconds
        self.clock = clock
        self.active = 0
        self.reserved_tokens = 0
        self._queue: list[_Waiter] = []

    @property
    def queued(self) -> int:
        return len(self._queue)

    def _fits(self, cost: int) -> bool:
        if self.active >= self.max_active:
            return False
        return self.policy != "token" or self.reserved_tokens + cost <= self.token_budget

    def _grant(self, cost: int, enqueued: float) -> Permit:
        self.active += 1
        self.reserved_tokens += cost
        return Permit(cost, max(0.0, self.clock() - enqueued), self)

    def _release(self, cost: int) -> None:
        self.active -= 1
        self.reserved_tokens -= cost
        self._dispatch()

    def _dispatch(self) -> None:
        index = 0
        while index < len(self._queue):
            waiter = self._queue[index]
            if waiter.future.done():
                self._queue.pop(index)
                continue
            if self._fits(waiter.cost):
                self._queue.pop(index)
                waiter.future.set_result(self._grant(waiter.cost, waiter.enqueued))
                continue
            if index == 0 and self.clock() - waiter.enqueued >= self.aging_seconds:
                return  # aged head: reserve all freed capacity for it
            index += 1

    async def acquire(self, cost: int, timeout: float) -> Permit:
        if self.policy == "token" and cost > self.token_budget:
            raise TooLarge(f"request needs {cost} tokens; budget is {self.token_budget}")
        now = self.clock()
        loop = asyncio.get_running_loop()
        waiter = _Waiter(cost, now, loop.create_future())
        self._queue.append(waiter)
        self._dispatch()
        if not waiter.future.done() and len(self._queue) > self.max_queue:
            self._queue.remove(waiter)
            raise QueueFull("admission queue is full")
        try:
            # asyncio.wait does not cancel the future on timeout, avoiding a grant/cancel race.
            await asyncio.wait({waiter.future}, timeout=max(0.0, timeout))
        except asyncio.CancelledError:
            self._abandon(waiter)
            raise
        if not waiter.future.done():
            self._abandon(waiter)
            raise QueueTimeout("deadline expired while waiting for admission")
        return waiter.future.result()

    def _abandon(self, waiter: _Waiter) -> None:
        if waiter.future.done() and not waiter.future.cancelled():
            waiter.future.result().release()  # granted but never used
            return
        waiter.future.cancel()
        if waiter in self._queue:
            self._queue.remove(waiter)
        self._dispatch()  # an abandoned head may have been blocking others
