"""Offline synthetic disruption evidence, deliberately separate from real-data benchmarks."""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from planner.agent import plan_with_checks
from planner.checker import check_itinerary
from planner.demo import businesses, DemoRouter
from planner.planner import Request, build_plan
from planner.recovery import replan_remaining
from planner.routing import RoutingError
from scripts.compare import stops_json


def evaluate():
    bs = businesses(); catalog = {b.gmap_id: b for b in bs}; router = DemoRouter()
    req = Request('Saturday', ('food','culture'), 80, required_meals=('Lunch',))
    original = plan_with_checks(bs, catalog, req, router=router).itinerary
    rows = []
    def recovery_case(name, expected, **kwargs):
        r = replan_remaining(original, bs, catalog, router=router, **kwargs)
        violations = check_itinerary(r.result.itinerary, catalog, router) if r.result.itinerary is not None else None
        closed = set(kwargs.get('closed_ids', []))
        ids = {s.business.gmap_id for s in r.result.itinerary.stops} if r.result.itinerary else set()
        preserved = r.completed == original.stops[:kwargs['completed_count']]
        passed = r.status == expected and preserved and not (ids & closed) and not violations
        rows.append(dict(case=name, expected=expected, actual=r.status, passed=passed,
            event=kwargs, before=stops_json(original),
            checker_findings=[asdict(v) for v in r.before_violations],
            completed=[s.business.gmap_id for s in r.completed],
            spent_estimate=r.spent, remaining_budget=r.remaining_request.budget,
            revised_suffix=stops_json(r.result.itinerary), attempts=r.result.attempts))
    recovery_case('closure_after_completed_lunch', 'replanned', completed_count=1,
                  now=original.stops[0].end_min, closed_ids=[original.stops[1].business.gmap_id])
    recovery_case('late_start', 'replanned', completed_count=0, now=720)
    recovery_case('all_venues_reported_unavailable', 'no_checked_plan', completed_count=0, now=600, closed_ids=list(catalog))
    recovery_case('late_start_misses_required_lunch', 'no_checked_plan', completed_count=0, now=900)
    for name, changed in [('insufficient_budget', replace(req, budget=0)),
                          ('meal_time_conflict', replace(req, start_min=900, end_min=1020))]:
        result = plan_with_checks(bs, catalog, changed, router=router)
        rows.append(dict(case=name, expected='no_checked_plan', actual='no_checked_plan' if result.itinerary is None else 'planned',
                         passed=result.itinerary is None, attempts=result.attempts))
    class Blocked(DemoRouter):
        def minutes_at(self, origin, destinations, *args):
            return [(float('inf'), 'unreachable') for _ in destinations]
    result = plan_with_checks(bs, catalog, req, router=Blocked())
    rows.append(dict(case='unreachable_routes', expected='no_checked_plan', actual='no_checked_plan' if result.itinerary is None else 'planned',
                     passed=result.itinerary is None, attempts=result.attempts))
    class Outage(DemoRouter):
        def minutes_at(self, *args): raise RoutingError('Simulated routing outage')
    try:
        replan_remaining(original, bs, catalog, completed_count=0, now=600, router=Outage())
        passed = False
    except RoutingError: passed = True
    rows.append(dict(case='route_service_outage', expected='explicit_service_error', passed=passed))
    # Simulate a stale first draft after a record changes; later drafts use fresh records.
    bad_id = original.stops[0].business.gmap_id
    updated = [replace(b, hours={'Saturday': 'Closed'}) if b.gmap_id == bad_id else b for b in bs]
    updated_catalog = {b.gmap_id: b for b in updated}
    calls = []
    def stale_once(bs, req, exclude, router):
        calls.append(exclude)
        return original if len(calls) == 1 else build_plan(bs, req, exclude, router)
    with patch('planner.agent.build_plan', side_effect=stale_once):
        result = plan_with_checks(updated, updated_catalog, req, router=router)
    rows.append(dict(case='stale_draft_check_reject_rebuild', expected='checked_rebuild',
                     passed=result.itinerary is not None and len(result.attempts)>1 and bad_id in result.excluded,
                     injection='Synthetic stale first draft; checker sees changed recorded hours. Not a live closure discovery.',
                     before=stops_json(original), after=stops_json(result.itinerary), attempts=result.attempts))
    return rows


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out', type=Path, default=ROOT/'evaluation/recovery.json')
    args=p.parse_args(); rows=evaluate()
    args.out.parent.mkdir(parents=True, exist_ok=True)
    args.out.write_text(json.dumps(dict(source='Synthetic fixtures and explicit fault injection; no live APIs or real-world success-rate claim',
        passed=sum(r['passed'] for r in rows), total=len(rows), cases=rows), indent=2,
        default=lambda x: asdict(x) if hasattr(x,'__dataclass_fields__') else sorted(x))+'\n')
    lines=['# Synthetic disruption evaluation', '',
           'Fictional venues, deterministic distance estimates and explicit fault injection. These results are regression evidence, not a real-world feasibility or chatbot comparison.', '',
           '| Scenario | Expected behavior | Passed |', '|---|---|---|']
    lines += [f"| {r['case']} | {r['expected']} | {r['passed']} |" for r in rows]
    lines += ['', 'Full before/after stops, checker findings and attempts are saved in recovery.json.',
              'No checked plan means the bounded search found no checked solution; it is not a proof of infeasibility.']
    args.out.with_suffix('.md').write_text('\n'.join(lines)+'\n')
    print(f"{sum(r['passed'] for r in rows)}/{len(rows)} synthetic scenarios passed; saved {args.out}")
    if not all(r['passed'] for r in rows): raise SystemExit(1)


if __name__ == '__main__': main()
