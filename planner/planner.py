"""Build a one-day itinerary with a greedy, constraint-aware search.

The planner only uses places whose recorded hours cover the visit, so most
checks pass by construction. The independent checker (checker.py) re-verifies
the final plan from the raw records.

Travel times come from a Router (road driving times). Without a router, the
straight-line estimate is used.
"""
import math
from dataclasses import dataclass, field

from .data import Business
from .geo import haversine_km, travel_minutes
from .hours import earliest_start, parse_day_hours
from .interests import interests_for, visit_minutes

DAYS = ("Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday")
PRICE_ESTIMATE = {"$": 12, "$$": 25, "$$$": 50, "$$$$": 90}  # USD per person, estimates
MISSING_PRICE_ESTIMATE = 15
BOSTON_ANCHOR = (42.3601, -71.0589)  # Boston Common; override with --anchor
SHORTLIST = 25  # candidates per step that get a road-time lookup


@dataclass(frozen=True)
class Request:
    day: str
    interests: tuple
    budget: float                 # estimated spend for the day, USD per person
    start_min: int = 10 * 60
    end_min: int = 20 * 60
    max_stops: int = 4
    anchor: tuple = BOSTON_ANCHOR
    radius_km: float = 20.0
    min_rating: float = 4.0
    min_reviews: int = 5
    end_point: tuple = None      # optional (lat, lon); the day must end with a drive there


@dataclass(frozen=True)
class Stop:
    business: Business
    interest: str
    arrival_min: int   # when the traveler arrives
    start_min: int     # visit start (later than arrival if waiting for opening)
    end_min: int
    travel_min: int    # travel from the previous stop (or the anchor)
    cost: float
    cost_source: str
    travel_source: str = "straight-line"  # 'road' or 'straight-line'


@dataclass
class Itinerary:
    request: Request
    stops: list = field(default_factory=list)

    @property
    def total_cost(self):
        return sum(s.cost for s in self.stops)


def estimate_cost(b):
    if b.price in PRICE_ESTIMATE:
        return PRICE_ESTIMATE[b.price], f"price tier {b.price} (estimate)"
    return MISSING_PRICE_ESTIMATE, "no price recorded (default estimate)"


def travel_lookup(router, origin, dest_list):
    """(minutes, source) for each (lat, lon) in dest_list, from origin."""
    if router is None:
        return [(math.ceil(travel_minutes(origin[0], origin[1], la, lo)), "straight-line")
                for la, lo in dest_list]
    return router.minutes(origin, dest_list)


def build_plan(businesses, req, exclude=frozenset(), router=None):
    if req.day not in DAYS:
        raise ValueError(f"unknown day: {req.day}")
    if not req.interests:
        raise ValueError("at least one interest is required")

    # Candidate pool: quality filter, hours known for the day, within radius.
    pool = []
    for b in businesses:
        if b.gmap_id in exclude:
            continue
        if b.rating < req.min_rating or b.n_reviews < req.min_reviews:
            continue
        matched = interests_for(b, req.interests)
        if not matched:
            continue
        parsed = parse_day_hours(b.hours.get(req.day))
        if parsed is None:  # hours not recorded: do not plan a stop we cannot verify
            continue
        if haversine_km(req.anchor[0], req.anchor[1], b.lat, b.lon) > req.radius_km:
            continue
        pool.append((b, matched, parsed))

    stops = []
    spent = 0.0
    cur_loc = req.anchor
    cur_time = req.start_min
    counts = {i: 0 for i in req.interests}
    cap = math.ceil(req.max_stops / len(req.interests))  # spread stops across interests
    used = set()

    while len(stops) < req.max_stops:
        # Step 1: cheap shortlist by straight-line distance from where we are now.
        cands = []
        for b, matched, parsed in pool:
            if b.gmap_id in used:
                continue
            open_interests = [i for i in matched if counts[i] < cap]
            if not open_interests:
                continue
            interest = min(open_interests, key=lambda i: counts[i])
            km = haversine_km(cur_loc[0], cur_loc[1], b.lat, b.lon)
            cands.append((km, b.gmap_id, b, interest, parsed))
        if not cands:
            break
        cands.sort(key=lambda c: (c[0], c[1]))
        shortlist = cands[:SHORTLIST]

        # Step 2: road travel times for the shortlist only.
        times = travel_lookup(router, cur_loc, [(c[2].lat, c[2].lon) for c in shortlist])
        # Step 2b: if the day must end at a point, time from each candidate to that point.
        # Driving is treated as symmetric, so the lookup runs from the end point.
        back = (travel_lookup(router, req.end_point, [(c[2].lat, c[2].lon) for c in shortlist])
                if req.end_point else None)

        # Step 3: pick the feasible candidate that wastes the least time.
        best = None
        for idx, ((km, _, b, interest, parsed), (travel, tsrc)) in enumerate(zip(shortlist, times)):
            arrival = cur_time + travel
            duration = visit_minutes(interest)
            start = earliest_start(parsed, arrival, duration)
            if start is None:
                continue
            end = start + duration
            if end > req.end_min:
                continue
            if back is not None and end + back[idx][0] > req.end_min:
                continue  # cannot get to the end point before the day ends
            cost, source = estimate_cost(b)
            if spent + cost > req.budget:
                continue
            key = (start - cur_time, -b.rating, -b.n_reviews, b.gmap_id)
            if best is None or key < best[0]:
                best = (key, b, interest, arrival, start, end, travel, tsrc, cost, source)

        if best is None:
            break
        _, b, interest, arrival, start, end, travel, tsrc, cost, source = best
        stops.append(Stop(b, interest, arrival, start, end, travel, cost, source, tsrc))
        used.add(b.gmap_id)
        counts[interest] += 1
        spent += cost
        cur_loc = (b.lat, b.lon)
        cur_time = end

    return Itinerary(req, stops)
