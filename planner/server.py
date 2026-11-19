"""Local web server: the planning page, a chat box that uses Claude, and the planning API.

Run:
    export ANTHROPIC_API_KEY=...        # your own key; only needed for the chat box
    python -m planner.server --data data/raw
    then open http://127.0.0.1:8000

The API key is read from the environment on this machine. It is never sent to the page
and never written to any file.

Endpoints:
    GET  /                 the planning page (web/index.html)
    POST /api/chat         {"message": "..."} -> {"reply": "...", "params": {...}}
    POST /api/plan         trip parameters -> checked plan per day, with map coordinates
"""
import argparse
import json
import os
import threading
import time
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from .agent import plan_trip
from .data import load_businesses
from .interests import INTEREST_NAMES
from .planner import BOSTON_ANCHOR, DAYS, Request
from .routing import Router

ROOT = Path(__file__).resolve().parents[1]
WEB_DIR = ROOT / "web"
MODEL = os.environ.get("ANTHROPIC_MODEL", "claude-sonnet-5-5")
ANTHROPIC_BASE = os.environ.get("ANTHROPIC_BASE_URL", "https://api.anthropic.com").rstrip("/")
NOMINATIM_URL = "https://nominatim.openstreetmap.org/search"
# Generic client name, as required for OpenStreetMap's Nominatim service.
GEOCODER_USER_AGENT = "massachusetts-trip-planner-local/0.1"
MA_VIEWBOX = "-73.6,41.2,-69.8,42.9"  # lon/lat bounds of Massachusetts

TRIP_TOOL = {
    "name": "set_trip_request",
    "description": "Set the parameters of a Massachusetts trip plan. Call this exactly once.",
    "input_schema": {
        "type": "object",
        "properties": {
            "first_day": {"type": "string", "enum": list(DAYS), "description": "first day of the trip"},
            "days": {"type": "integer", "minimum": 1, "maximum": 7, "description": "number of consecutive days"},
            "interests": {"type": "array", "items": {"type": "string", "enum": list(INTEREST_NAMES)}},
            "budget_per_day": {"type": "number", "description": "estimated spend per day, USD per person"},
            "start_time": {"type": "string", "description": "HH:MM, 24-hour"},
            "end_time": {"type": "string", "description": "HH:MM, 24-hour"},
            "max_stops_per_day": {"type": "integer", "minimum": 1, "maximum": 6},
            "start_place": {"type": ["string", "null"], "description": "where the day starts, e.g. 'Harvard Square'; null for Boston Common"},
            "end_place": {"type": ["string", "null"], "description": "where the day must end; null if no fixed end"},
            "notes": {"type": "string", "description": "requests the planner cannot act on, such as 'no museums'"},
        },
        "required": ["first_day", "days", "interests", "budget_per_day", "start_time", "end_time"],
    },
}

SYSTEM_PROMPT = (
    "You help plan one-day or multi-day trips in Massachusetts. Read the user's message and call "
    "set_trip_request with the parameters. Fill in defaults for anything not stated: first day Saturday, "
    "1 day, interests food and culture, budget 80 per day, 10:00 to 20:00, 4 stops per day, start and end "
    "not fixed. Use Massachusetts place names for start_place and end_place. Put requests the planner cannot "
    "handle (for example booking or live availability) in notes. Then reply briefly in the user's language, "
    "saying what you assumed."
)


class HttpError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status = status


# ---------- Claude ----------

def call_claude_for_params(message):
    key = os.environ.get("ANTHROPIC_API_KEY")
    if not key:
        raise HttpError(503, "ANTHROPIC_API_KEY is not set on this computer. Set it, then restart the server.")
    body = {
        "model": MODEL,
        "max_tokens": 1024,
        "system": SYSTEM_PROMPT,
        "tools": [TRIP_TOOL],
        "tool_choice": {"type": "tool", "name": "set_trip_request"},
        "messages": [{"role": "user", "content": message}],
    }
    req = urllib.request.Request(
        f"{ANTHROPIC_BASE}/v1/messages", data=json.dumps(body).encode("utf-8"), method="POST",
        headers={"content-type": "application/json", "x-api-key": key, "anthropic-version": "2023-06-01"})
    try:
        with urllib.request.urlopen(req, timeout=60) as resp:
            data = json.loads(resp.read().decode("utf-8"))
    except urllib.error.HTTPError as e:
        raise HttpError(502, f"Claude API returned HTTP {e.code}. Check the API key and model name.")
    except (urllib.error.URLError, OSError) as e:
        raise HttpError(502, f"Could not reach the Claude API: {e}")

    params, reply_parts = None, []
    for block in data.get("content", []):
        if block.get("type") == "tool_use" and block.get("name") == "set_trip_request":
            params = block.get("input")
        elif block.get("type") == "text":
            reply_parts.append(block.get("text", ""))
    if params is None:
        raise HttpError(502, "Claude did not return trip parameters. Try rewording the request.")
    return {"reply": "\n".join(p for p in reply_parts if p).strip(), "params": params}


# ---------- Geocoding ----------

class Geocoder:
    def __init__(self):
        self.cache = {}
        self.lock = threading.Lock()
        self.last_call = 0.0

    def lookup(self, text):
        """Return {'lat', 'lon', 'label'} for a Massachusetts place name, or raise HttpError."""
        key = text.strip().lower()
        if key in self.cache:
            return self.cache[key]
        with self.lock:  # Nominatim asks for at most one request per second
            wait = 1.0 - (time.time() - self.last_call)
            if wait > 0:
                time.sleep(wait)
            self.last_call = time.time()
            qs = urllib.parse.urlencode({"q": text, "format": "json", "limit": 1,
                                         "countrycodes": "us", "viewbox": MA_VIEWBOX, "bounded": 0})
            req = urllib.request.Request(f"{NOMINATIM_URL}?{qs}", headers={"User-Agent": GEOCODER_USER_AGENT})
            try:
                with urllib.request.urlopen(req, timeout=20) as resp:
                    hits = json.loads(resp.read().decode("utf-8"))
            except (urllib.error.URLError, OSError, ValueError) as e:
                raise HttpError(502, f"Could not look up '{text}': {e}")
        if not hits:
            raise HttpError(400, f"Could not find '{text}' in Massachusetts. Try a more specific name.")
        place = {"lat": float(hits[0]["lat"]), "lon": float(hits[0]["lon"]), "label": hits[0].get("display_name", text)}
        self.cache[key] = place
        return place


# ---------- Planning ----------

def parse_clock(text):
    h, m = str(text).split(":")
    return int(h) * 60 + int(m)


def build_request(body, geocoder):
    day = body.get("day") or body.get("first_day") or "Saturday"
    if day not in DAYS:
        raise HttpError(400, f"unknown day: {day}")
    n_days = int(body.get("days", 1))
    if not 1 <= n_days <= 7:
        raise HttpError(400, "days must be between 1 and 7")
    interests = tuple(i for i in body.get("interests", ["food", "culture"]) if i in INTEREST_NAMES)
    if not interests:
        raise HttpError(400, "pick at least one interest")
    start_text = (body.get("start_place") or "").strip()
    end_text = (body.get("end_place") or "").strip()
    start = geocoder.lookup(start_text) if start_text else {
        "lat": BOSTON_ANCHOR[0], "lon": BOSTON_ANCHOR[1], "label": "Boston Common"}
    end = geocoder.lookup(end_text) if end_text else None
    req = Request(
        day=day, interests=interests, budget=float(body.get("budget_per_day", body.get("budget", 80))),
        start_min=parse_clock(body.get("start_time", "10:00")), end_min=parse_clock(body.get("end_time", "20:00")),
        max_stops=int(body.get("max_stops_per_day", body.get("max_stops", 4))),
        anchor=(start["lat"], start["lon"]), radius_km=20.0,
        end_point=(end["lat"], end["lon"]) if end else None)
    if req.end_min <= req.start_min:
        raise HttpError(400, "the end time must be after the start time")
    return req, n_days, start, end


def fmt(minutes):
    return f"{(int(minutes) // 60) % 24:02d}:{int(minutes) % 60:02d}"


def serialize_plan(trip, req, start, end, router, day_count):
    days = []
    total = 0.0
    for day, result in trip:
        attempts = []
        for a in result.attempts:
            if "note" in a:
                attempts.append({"n": a["attempt"], "stops": 0, "note": a["note"], "violations": []})
            else:
                attempts.append({"n": a["attempt"], "stops": a["stops"],
                                 "violations": [{"rule": v.rule, "message": v.message} for v in a["violations"]]})
        stops = []
        if result.itinerary is not None:
            for s in result.itinerary.stops:
                b = s.business
                total += s.cost
                stops.append({
                    "name": b.name, "address": b.address, "lat": b.lat, "lon": b.lon,
                    "interest": s.interest, "start": fmt(s.start_min), "end": fmt(s.end_min),
                    "start_min": s.start_min, "end_min": s.end_min,
                    "travel_min": s.travel_min, "travel_source": s.travel_source,
                    "cost": s.cost, "cost_source": s.cost_source,
                    "rating": b.rating, "reviews": b.n_reviews, "hours": b.hours.get(day),
                    "url": b.url,
                })
        days.append({"day": day, "planned": result.itinerary is not None, "stops": stops, "attempts": attempts})
    return {
        "start": {"lat": start["lat"], "lon": start["lon"], "label": start["label"]},
        "end": {"lat": end["lat"], "lon": end["lon"], "label": end["label"]} if end else None,
        "days": days, "total_cost": total, "budget_per_day": req.budget,
        "road_routing_offline": router.offline if router else True,
    }


class App:
    def __init__(self, data_dir):
        print(f"Loading businesses from {data_dir} ...", flush=True)
        self.businesses, self.stats = load_businesses(data_dir)
        self.catalog = {b.gmap_id: b for b in self.businesses}
        self.router = Router(cache_path=Path(data_dir).parent / "route_cache.json")
        self.geocoder = Geocoder()
        print(f"Loaded {self.stats['kept']} businesses.", flush=True)

    def plan(self, body):
        req, n_days, start, end = build_request(body, self.geocoder)
        trip = plan_trip(self.businesses, self.catalog, req, n_days, router=self.router)
        return serialize_plan(trip, req, start, end, self.router, n_days)


def make_handler(app):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt_, *args):  # keep the console quiet
            pass

        def _send(self, status, payload, content_type="application/json; charset=utf-8"):
            body = payload if isinstance(payload, bytes) else json.dumps(payload, ensure_ascii=False).encode("utf-8")
            self.send_response(status)
            self.send_header("Content-Type", content_type)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def _read_json(self):
            length = int(self.headers.get("Content-Length", 0) or 0)
            raw = self.rfile.read(length) if length else b"{}"
            try:
                return json.loads(raw.decode("utf-8") or "{}")
            except ValueError:
                raise HttpError(400, "request body must be JSON")

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, (WEB_DIR / "index.html").read_bytes(), "text/html; charset=utf-8")
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            try:
                body = self._read_json()
                if self.path == "/api/chat":
                    message = (body.get("message") or "").strip()
                    if not message:
                        raise HttpError(400, "type a request first")
                    self._send(200, call_claude_for_params(message))
                elif self.path == "/api/plan":
                    self._send(200, app.plan(body))
                else:
                    self._send(404, {"error": "not found"})
            except HttpError as e:
                self._send(e.status, {"error": str(e)})
            except Exception as e:  # report unexpected failures to the page instead of hanging
                self._send(500, {"error": f"server error: {e}"})

    return Handler


def main(argv=None):
    p = argparse.ArgumentParser(description="Run the trip planner web page and API on this computer.")
    p.add_argument("--data", default=str(ROOT / "data" / "raw"))
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=8000)
    args = p.parse_args(argv)
    app = App(args.data)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(app))
    server.daemon_threads = True
    print(f"Open http://{args.host}:{args.port} in your browser. Press Ctrl+C to stop.", flush=True)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
