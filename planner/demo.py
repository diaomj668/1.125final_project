"""Synthetic, deterministic demonstration. No real venues or live API calls."""
import math
from .data import Business
from .geo import haversine_km
from .planner import DAYS
from .routing import RoutingError


def businesses():
    specs = [
        ("gallery", "DEMO Gallery", "Museum", 42.3603, -71.0588, 500),
        ("history", "DEMO History Hall", "Museum", 42.3610, -71.0590, 400),
        ("art", "DEMO Art Room", "Museum", 42.3620, -71.0590, 300),
        ("lunch", "DEMO Lunch Kitchen", "Restaurant", 42.3605, -71.0585, 200),
        ("diner", "DEMO Replacement Diner", "Restaurant", 42.3615, -71.0580, 100),
        ("park", "DEMO Garden", "Park", 42.3600, -71.0570, 50),
    ]
    return [Business(gid, name, name + ", Boston, MA 02108", lat, lon,
                     (category,), 4.5, reviews, "$", {day: "9AM–8PM" for day in DAYS},
                     "https://example.invalid/demo/" + gid)
            for gid, name, category, lat, lon, reviews in specs]


class DemoRouter:
    offline = True
    used_google = False
    notes = {"Synthetic demo: deterministic distance estimates, no live routing calls."}
    shortlist_limit = 25

    def __init__(self, mode="walking", parking=0):
        if mode == "transit":
            raise RoutingError("Synthetic demo supports walking or driving only; transit is not simulated.")
        self.mode, self.parking_min = mode, parking if mode == "driving" else 0

    def minutes_at(self, origin, destinations, depart_min=0, trip_date=None):
        speed = 4.5 if self.mode == "walking" else 25
        return [(math.ceil(haversine_km(*origin, *point)*1.3/speed*60) + self.parking_min,
                 "demo-estimate") for point in destinations]


class DemoGeocoder:
    def lookup(self, text):
        if text.strip().casefold() not in ("boston", "boston common"):
            from .server import HttpError
            raise HttpError(400, "Synthetic demo accepts Boston or Boston Common only; leave start/end blank for the default.")
        return {"lat": 42.3601, "lon": -71.0589, "label": "DEMO Boston Common anchor", "city": "Boston"}
