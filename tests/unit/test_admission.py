import asyncio

import pytest

from inference_bench.admission import AdmissionController, QueueFull, QueueTimeout, TooLarge


class Clock:
    def __init__(self) -> None:
        self.now = 0.0

    def __call__(self) -> float:
        return self.now


async def settle() -> None:
    for _ in range(5):
        await asyncio.sleep(0)


def controller(**kw: object) -> AdmissionController:
    options: dict[str, object] = dict(
        policy="token", max_active=8, token_budget=100, max_queue=8, aging_seconds=2.0
    )
    options.update(kw)
    return AdmissionController(**options)  # type: ignore[arg-type]


async def waiting(c: AdmissionController, cost: int, timeout: float = 30) -> asyncio.Task:
    task = asyncio.create_task(c.acquire(cost, timeout))
    await settle()
    return task


def assert_empty(c: AdmissionController) -> None:
    assert (c.active, c.reserved_tokens, c.queued) == (0, 0, 0)


async def test_count_policy_ignores_tokens_and_is_fifo() -> None:
    c = controller(policy="count", max_active=1, token_budget=1)
    first = await c.acquire(10_000, 1)
    second, third = await waiting(c, 5), await waiting(c, 5)
    assert not second.done() and not third.done()
    first.release()
    await settle()
    assert second.done() and not third.done()
    second.result().release()
    await settle()
    third.result().release()
    assert_empty(c)


async def test_token_budget_blocks_until_reservation_is_released() -> None:
    c = controller()
    big = await c.acquire(80, 1)
    later = await waiting(c, 40)
    assert not later.done() and c.reserved_tokens == 80
    big.release()
    await settle()
    assert c.reserved_tokens == 40
    later.result().release()
    assert_empty(c)


async def test_short_request_may_bypass_a_young_blocked_head() -> None:
    clock = Clock()
    c = controller(clock=clock)
    running = await c.acquire(60, 1)
    long = await waiting(c, 90)
    short = await waiting(c, 20)
    assert short.done() and not long.done()
    short.result().release()
    running.release()
    await settle()
    long.result().release()
    assert_empty(c)


async def test_aged_head_is_not_overtaken_so_long_requests_cannot_starve() -> None:
    clock = Clock()
    c = controller(clock=clock)
    running = await c.acquire(60, 1)
    long = await waiting(c, 90)
    clock.now = 2.0
    short = await waiting(c, 20)
    assert not short.done(), "would fit, but must not overtake the aged head"
    running.release()
    await settle()
    assert long.done() and not short.done()
    long.result().release()
    await settle()
    short.result().release()
    assert_empty(c)


async def test_queue_full_is_rejected_immediately() -> None:
    c = controller(policy="count", max_active=1, max_queue=1)
    held = await c.acquire(1, 1)
    queued = await waiting(c, 1)
    with pytest.raises(QueueFull):
        await c.acquire(1, 1)
    held.release()
    await settle()
    queued.result().release()
    assert_empty(c)


async def test_zero_length_queue_still_admits_when_capacity_is_free() -> None:
    c = controller(max_queue=0)
    (await c.acquire(1, 1)).release()
    assert_empty(c)


async def test_wait_timeout_removes_the_waiter() -> None:
    c = controller(policy="count", max_active=1)
    held = await c.acquire(1, 1)
    with pytest.raises(QueueTimeout):
        await c.acquire(1, 0.01)
    assert c.queued == 0
    held.release()
    assert_empty(c)


async def test_cancelling_an_aged_head_unblocks_the_requests_behind_it() -> None:
    clock = Clock()
    c = controller(clock=clock)
    running = await c.acquire(60, 1)
    long = await waiting(c, 90)
    clock.now = 5.0
    short = await waiting(c, 20)
    long.cancel()
    await settle()
    assert short.done()
    short.result().release()
    running.release()
    assert_empty(c)


async def test_cancel_racing_a_grant_does_not_leak_a_permit() -> None:
    c = controller(policy="count", max_active=1)
    held = await c.acquire(1, 1)
    queued = await waiting(c, 1)
    held.release()  # grants the waiter's future...
    queued.cancel()  # ...before its task can resume
    with pytest.raises(asyncio.CancelledError):
        await queued
    assert_empty(c)


async def test_double_release_creates_no_phantom_capacity() -> None:
    c = controller()
    permit = await c.acquire(10, 1)
    permit.release()
    permit.release()
    assert_empty(c)


async def test_request_larger_than_budget_is_never_queued() -> None:
    with pytest.raises(TooLarge):
        await controller().acquire(101, 1)
