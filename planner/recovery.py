"""User-reported disruptions; completed stops are immutable, costs are estimates."""
from dataclasses import dataclass, replace
import math

from .agent import PlanResult, plan_with_checks
from .checker import check_itinerary, Violation
from .planner import Itinerary, travel_lookup


@dataclass
class Recovery:
    result: PlanResult
    remaining_request: object
    before_violations: list
    completed: list
    previous: list
    current: tuple
    spent: float
    status: str


def replan_remaining(itinerary, businesses, catalog, *, completed_count, now,
                     closed_ids=(), current=None, router=None, exclude=()):
    """Recheck the original suffix, then build/check a replacement under unchanged limits.

    Completion is a chronological prefix. The default current position is the last
    completed stop (or original start); callers may supply an actual position.
    No-plan means no checked plan found by this bounded search, not proof of infeasibility.
    """
    req = itinerary.request
    if type(completed_count) is not int or not 0 <= completed_count <= len(itinerary.stops):
        raise ValueError("Completed stops must be a prefix of the saved itinerary.")
    completed = itinerary.stops[:completed_count]
    previous = itinerary.stops[completed_count:]
    earliest = completed[-1].end_min if completed else req.start_min
    if type(now) is not int or not earliest <= now <= req.end_min:
        raise ValueError("Current time must follow completed visits and not exceed the original end time.")
    closed = frozenset(closed_ids) | req.unavailable_ids
    if closed & {s.business.gmap_id for s in completed}:
        raise ValueError("Report a future stop as closed; completed stops cannot be removed.")
    if not closed <= set(catalog):
        raise ValueError("Unknown closed place ID.")
    current = current if current is not None else ((completed[-1].business.lat, completed[-1].business.lon) if completed else req.anchor)
    if not isinstance(current, (tuple, list)) or len(current) != 2 or any(isinstance(x, bool) or not isinstance(x, (float, int)) or not math.isfinite(x) for x in current):
        raise ValueError("Current position needs finite latitude and longitude.")
    if not 41.2 <= current[0] <= 42.9 or not -73.6 <= current[1] <= -69.8:
        raise ValueError("Current position must be in the Massachusetts demo area.")
    current = tuple(current)
    spent = sum(s.cost for s in completed)
    remaining = replace(req, anchor=current, area_anchor=req.area_anchor or req.anchor,
                        start_min=now, budget=req.budget-spent,
                        max_stops=req.max_stops-len(completed), unavailable_ids=closed,
                        completed_meals=tuple(set(req.completed_meals) | {s.meal for s in completed if s.meal}))
    before = check_itinerary(Itinerary(remaining, previous), catalog, router)
    excluded = set(exclude) | closed | {s.business.gmap_id for s in completed}
    if previous:
        result = plan_with_checks(businesses, catalog, remaining, initial_exclude=frozenset(excluded), router=router)
    else:
        result = PlanResult(None, [], frozenset(excluded))
    # An empty suffix is a valid finished day only if every remaining obligation,
    # including travel to a fixed endpoint, can be checked.
    if result.itinerary is None and not previous:
        violations = check_itinerary(Itinerary(remaining, []), catalog, router)
        if remaining.end_point:
            minutes, _ = travel_lookup(router, current, [remaining.end_point], now, remaining.trip_date)[0]
            if not math.isfinite(minutes) or now + minutes > remaining.end_min:
                violations.append(Violation(None, "end_leg", "Cannot reach the fixed endpoint before the original end time"))
        result = PlanResult(None if violations else Itinerary(remaining, []),
                            [{"attempt": 1, "stops": 0, "violations": violations}], frozenset(excluded))
    return Recovery(result, remaining, before, completed, previous, current, spent,
                    "replanned" if result.itinerary is not None and previous else "finished" if result.itinerary is not None else "no_checked_plan")
