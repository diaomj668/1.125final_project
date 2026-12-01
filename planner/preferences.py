"""Transparent theme and variety preferences, separate from hard constraints."""
from .interests import NIGHTLIFE_START, SNACK_CATEGORIES


def categories(business):
    return {c.casefold() for c in business.categories}


def activity_family(business, interest):
    cats = categories(business)
    primary = business.categories[0].casefold() if business.categories else ""
    if primary.endswith("restaurant"):
        return "restaurant"
    groups = (
        ("art", {"art museum", "art gallery"}),
        ("history", {"history museum", "historical landmark", "historical place museum"}),
        ("science", {"science museum", "planetarium"}),
        ("museum", {"museum"}),
        ("library", {"library"}),
        ("garden", {"garden", "botanical garden"}),
        ("beach", {"beach"}),
        ("trail", {"hiking area", "nature preserve"}),
        ("park", {"park", "city park"}),
        ("bakery", {"bakery", "bagel shop", "donut shop"}),
        ("cafe", {"cafe", "coffee shop"}),
        ("dessert", {"ice cream shop"}),
        ("music", {"live music venue", "night club"}),
        ("brewery", {"brewery"}),
        ("bar", {"bar", "cocktail bar", "pub", "lounge"}),
        ("restaurant", {"restaurant", "american restaurant", "italian restaurant", "pizza restaurant", "seafood restaurant", "chinese restaurant"}),
        ("mall", {"shopping mall", "department store", "discount store"}),
    )
    # A park/market with a secondary historical tag is still primarily a
    # park/market, rather than a specialist history museum.
    for family, group in groups:
        if primary in group:
            return family
    for family, group in groups:
        if cats & group:
            return family
    return interest


def theme_affinity(business, interest):
    cats = categories(business)
    family = activity_family(business, interest)
    if interest == "food":
        primary = business.categories[0].casefold() if business.categories else ""
        return 3.0 if primary.endswith("restaurant") or primary in SNACK_CATEGORIES | {"diner", "bar & grill"} else -4.0
    if interest == "culture":
        primary = business.categories[0].casefold() if business.categories else ""
        if primary in {"art museum", "history museum", "science museum", "museum", "art gallery", "library", "historical place museum"}:
            return 10.0
        if primary == "historical landmark":
            return 8.0
        if family in {"park", "garden", "mall"} or cats & {"aquarium", "food court"}:
            return -3.0
        if family in {"art", "history", "science", "museum", "library"}:
            return 3.0
        return 0.0  # generic tourist attraction is still eligible
    if interest == "nightlife":
        primary = business.categories[0].casefold() if business.categories else ""
        if primary in {"bar", "cocktail bar", "pub", "brewery", "lounge", "night club", "live music venue"}:
            return 6.0
        return 1.0
    if interest == "shopping" and cats & {"gift shop", "souvenir store", "book store", "antique store", "craft store"}:
        return 3.0
    return 0.0


def variety_penalty(business, interest, stops):
    family = activity_family(business, interest)
    repeated = sum(activity_family(s.business, s.interest) == family for s in stops)
    return 3.5 * repeated


def itinerary_quality(itinerary):
    """Rank only already-checked candidates; coverage is not a stop-count target."""
    stops = itinerary.stops
    families = {activity_family(s.business, s.interest) for s in stops}
    coverage = len({s.interest for s in stops})
    wait = sum(s.start_min-s.arrival_min for s in stops)
    travel = sum(s.travel_min for s in stops)
    active = sum(s.end_min-s.start_min for s in stops)
    theme = sum(theme_affinity(s.business, s.interest) for s in stops)
    utility = 3*len(families) + .012*active + theme - .025*wait - .04*travel
    return coverage, utility, -itinerary.total_cost


def planning_notes(itinerary, req):
    """Factual user-facing limitations and tradeoffs; no generated prose claims."""
    notes = []
    stops = itinerary.stops if itinerary is not None else []
    if "nightlife" in req.interests:
        notes.append("Nightlife is scheduled from 17:00 and must fit recorded venue hours and your end time. Venue hours do not verify events or performances.")
        if req.end_min < NIGHTLIFE_START + 75:
            notes.append("Your time window cannot fit a 75-minute nightlife visit after 17:00. Extend the end time or change the selected interests.")
        elif stops and stops[0].interest == "nightlife" and req.start_min < NIGHTLIFE_START:
            notes.append("This is an evening itinerary; daytime before the first visit is unplanned. A later start time can avoid arriving hours before the first activity.")
    if not stops:
        return notes
    present = {s.interest for s in stops}
    missing = set(req.interests)-present
    if missing:
        notes.append("No visit for " + ", ".join(sorted(missing)) + " was found in this bounded search under the stated limits.")
    if any(s.interest == "food" and not s.meal for s in stops):
        notes.append("Snack / cafe visits are optional recorded-category food experiences. They do not replace required meals; estimated food visit length remains 60 minutes.")
    if any(s.interest == "culture" and theme_affinity(s.business,"culture") <= 0 for s in stops):
        notes.append("Some culture visits are broad tourist attractions rather than specialist museums or historical venues; review whether these match your interests.")
    if any(s.interest == "nightlife" and theme_affinity(s.business,"nightlife") < 6 for s in stops):
        notes.append("Some evening stops are restaurants with secondary bar categories. Confirm their evening atmosphere, services and current availability before visiting.")
    remaining = req.budget-itinerary.total_cost
    if req.end_min-stops[-1].end_min >= 120:
        end = f"{stops[-1].end_min//60:02d}:{stops[-1].end_min%60:02d}"
        notes.append(f"This compact plan's last visit ends at {end}; later time is unplanned, not extra sightseeing. Remaining estimated place budget: ${remaining:g}.")
    if any(s.cost_source.startswith("no price") for s in stops):
        notes.append("Missing prices use the $15 default estimate, including public spaces; no zero-cost admission or current price has been verified.")
    return notes
