"""What the predictions are worth: compare ways of deciding when to maintain.

All costs are relative to one planned job (cost 1). They are illustrative.
A job can only happen in a shutdown window, and needs `lead` cycles of notice.
"""

import numpy as np

LEAD, WINDOW_EVERY = 20, 14


def job_cycle(order_cycle: int, lead: int = LEAD, every: int = WINDOW_EVERY) -> int:
    """First shutdown window at least `lead` cycles after ordering."""
    return int(np.ceil((order_cycle + lead) / every) * every)


def outcome(order_cycle: int | None, life: int, **kw) -> tuple[int, bool]:
    """(cycles in service, failed in service) for one unit."""
    if order_cycle is None:
        return life, True
    job = job_cycle(order_cycle, **kw)
    return (job, False) if job < life else (life, True)


def first_order(estimate: np.ndarray, threshold: float = LEAD + WINDOW_EVERY) -> int | None:
    """First cycle at which the estimated life left no longer covers notice plus one window."""
    hit = np.flatnonzero(np.asarray(estimate) <= threshold)
    return int(hit[0]) + 1 if len(hit) else None


def cost_rate(outcomes, failure_cost: float) -> float:
    """Total cost per 1,000 cycles in service, so stopping too early is penalised too."""
    used = sum(o[0] for o in outcomes)
    return 1000 * sum(failure_cost if o[1] else 1.0 for o in outcomes) / used


def best_fixed_age(lives, failure_cost: float, every: int = WINDOW_EVERY) -> int:
    """The replacement age, on a shutdown window, that was cheapest for these units."""
    ages = range(every, int(max(lives)) + every, every)
    return min(ages, key=lambda a: cost_rate([fixed_age(a, n) for n in lives], failure_cost))


def fixed_age(age: int, life: int) -> tuple[int, bool]:
    return (age, False) if age < life else (life, True)


def perfect(life: int, every: int = WINDOW_EVERY) -> tuple[int, bool]:
    """The last window before failure, known in advance."""
    job = (life - 1) // every * every
    return (job, False) if job > 0 else (life, True)
