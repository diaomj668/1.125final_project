"""Driving times along the road network, from the public OSRM server.

OSRM routes over OpenStreetMap roads. It gives typical driving times, not live
traffic. If the server cannot be reached, the router falls back to the
straight-line estimate for those pairs and labels them as such.

Results are cached in a JSON file, so repeated runs do not call the server again.
The public demo server is for light use only; do not run large batches against it.
"""
import json
import math
import urllib.error
import urllib.request
from pathlib import Path

from .geo import travel_minutes

OSRM_TABLE_URL = "https://router.project-osrm.org/table/v1/driving/"
TIMEOUT_SECONDS = 20


class Router:
    def __init__(self, cache_path=None, use_network=True):
        self.cache_path = Path(cache_path) if cache_path else None
        self.use_network = use_network
        self.cache = {}
        self.offline = False
        if self.cache_path and self.cache_path.exists():
            self.cache = json.loads(self.cache_path.read_text(encoding="utf-8"))

    @staticmethod
    def _key(origin, dest):
        return f"{origin[0]:.5f},{origin[1]:.5f}>{dest[0]:.5f},{dest[1]:.5f}"

    def _fetch(self, origin, dests):
        coords = [origin] + dests
        path = ";".join(f"{lon:.6f},{lat:.6f}" for lat, lon in coords)
        url = f"{OSRM_TABLE_URL}{path}?sources=0&annotations=duration"
        with urllib.request.urlopen(url, timeout=TIMEOUT_SECONDS) as resp:
            data = json.loads(resp.read().decode("utf-8"))
        if data.get("code") != "Ok":
            raise ValueError(data.get("code"))
        return data["durations"][0][1:]

    def minutes(self, origin, dests):
        """Driving minutes (rounded up) from origin to each destination.
        Returns a list of (minutes, source); source is 'road' or 'straight-line'."""
        missing = [d for d in dests if self._key(origin, d) not in self.cache]
        if missing and self.use_network and not self.offline:
            try:
                secs = self._fetch(origin, missing)
                for d, s in zip(missing, secs):
                    if s is not None:
                        self.cache[self._key(origin, d)] = s / 60.0
                self._save()
            except (urllib.error.URLError, OSError, ValueError, KeyError, json.JSONDecodeError):
                self.offline = True

        out = []
        for d in dests:
            m = self.cache.get(self._key(origin, d))
            if m is None:
                out.append((math.ceil(travel_minutes(origin[0], origin[1], d[0], d[1])), "straight-line"))
            else:
                out.append((math.ceil(m), "road"))
        return out

    def _save(self):
        if self.cache_path:
            self.cache_path.parent.mkdir(parents=True, exist_ok=True)
            self.cache_path.write_text(json.dumps(self.cache), encoding="utf-8")
