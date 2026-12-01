"""Hard cases on the real Massachusetts catalog: three rejections and one simulated closure replan.

Uses the saved metadata file, not the synthetic demo. Travel uses the straight-line
estimate (no routing service), so results are deterministic and need no network.
Expected outcomes are fixed in advance; a case passes only if the actual outcome matches.
"""
import argparse
from dataclasses import asdict, replace
import json
from pathlib import Path
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from planner.agent import plan_with_checks
from planner.checker import check_itinerary
from planner.data import load_businesses
from planner.planner import BOSTON_ANCHOR, Request
from planner.recovery import replan_remaining
from scripts.compare import stops_json

GOSNOLD = (41.4585, -70.6750)  # approximate town centre, small area


def clock(m):
    return f"{m // 60:02d}:{m % 60:02d}"


def run(data_dir):
    businesses, stats = load_businesses(data_dir)
    catalog = {b.gmap_id: b for b in businesses}
    rows = []

    def record(case, expected, actual, passed, **detail):
        rows.append(dict(case=case, expected=expected, actual=actual, passed=passed, **detail))

    base = Request('Saturday', ('food', 'culture'), 120, required_meals=('Lunch',), max_stops=4,
                   travel_mode='driving')

    # 1. Simulated closure on real records: complete the first stop, report the second as closed.
    original = plan_with_checks(businesses, catalog, base).itinerary
    if original is None or len(original.stops) < 3:
        raise SystemExit('The base request did not produce a plan with at least three stops.')
    closed_id = original.stops[1].business.gmap_id
    recovery = replan_remaining(original, businesses, catalog, completed_count=1,
                                now=original.stops[0].end_min, closed_ids=[closed_id])
    revised_ids = {s.business.gmap_id for s in recovery.result.itinerary.stops} if recovery.result.itinerary else set()
    violations = check_itinerary(recovery.result.itinerary, catalog) if recovery.result.itinerary else None
    completed_ok = recovery.completed == original.stops[:1]
    passed = (recovery.status == 'replanned' and closed_id not in revised_ids and not violations and completed_ok)
    record('real_closure_replan', 'replanned without the closed place', recovery.status, passed,
           closed_place=original.stops[1].business.name,
           original=stops_json(original),
           checker_findings_before_rebuild=[asdict(v) for v in recovery.before_violations],
           completed=[s.business.name for s in recovery.completed],
           revised_suffix=stops_json(recovery.result.itinerary),
           attempts=recovery.result.attempts, search_notes=recovery.search_notes,
           remaining_budget=recovery.remaining_request.budget)

    # 2. Impossible budget: $3 per day for up to four stops.
    result = plan_with_checks(businesses, catalog, replace(base, budget=3))
    record('impossible_budget', 'no checked plan', 'no_checked_plan' if result.itinerary is None else 'planned',
           result.itinerary is None, attempts=result.attempts)

    # 3. Meal-time conflict: start at 11:00 but breakfast is required (window ends 10:30).
    result = plan_with_checks(businesses, catalog, replace(base, start_min=11 * 60, required_meals=('Breakfast',)))
    record('breakfast_after_window', 'no checked plan', 'no_checked_plan' if result.itinerary is None else 'planned',
           result.itinerary is None, attempts=result.attempts)

    # 4. Sparse area: Gosnold, 5 km radius, nightlife only.
    sparse = replace(base, anchor=GOSNOLD, radius_km=5.0, interests=('nightlife',),
                     required_meals=(), max_stops=4, budget=200)
    result = plan_with_checks(businesses, catalog, sparse)
    count = len(result.itinerary.stops) if result.itinerary else 0
    record('sparse_area_fewer_stops', 'fewer than four stops or none, with no violations',
           f'{count} stop(s)' if result.itinerary else 'no_checked_plan',
           count < 4 and (result.itinerary is None or not check_itinerary(result.itinerary, catalog)),
           stops=stops_json(result.itinerary), attempts=result.attempts)

    return rows, stats


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=ROOT / 'data/raw')
    p.add_argument('--out', type=Path, default=ROOT / 'evaluation/hard_cases.json')
    args = p.parse_args()
    rows, stats = run(str(args.data))
    args.out.parent.mkdir(parents=True, exist_ok=True)
    payload = dict(source='Real metadata snapshot (Sep 2021); simulated disruptions; straight-line travel estimates; no live APIs',
                   catalog_records=stats['kept'], passed=sum(r['passed'] for r in rows), total=len(rows), cases=rows)
    args.out.write_text(json.dumps(payload, indent=2, ensure_ascii=False, default=lambda x: asdict(x) if hasattr(x, '__dataclass_fields__') else str(x)) + '\n', encoding='utf-8')
    lines = ['# Hard cases on the real catalog', '',
             'Real metadata (Sep 2021 snapshot), simulated disruptions, straight-line travel estimates, no live APIs. Expected outcomes are fixed before running. No live closure was observed or verified.', '',
             '| Case | Expected | Actual | Passed |', '|---|---|---|---|']
    lines += [f"| {r['case']} | {r['expected']} | {r['actual']} | {r['passed']} |" for r in rows]
    lines += ['', 'Full stops, checker findings and attempts are in hard_cases.json.',
              'A no-plan result means the bounded search found no checked plan; it is not proof that none exists.']
    args.out.with_suffix('.md').write_text('\n'.join(lines) + '\n', encoding='utf-8')
    print(f"{payload['passed']}/{payload['total']} hard cases passed; saved {args.out}")
    if payload['passed'] != payload['total']:
        raise SystemExit(1)


if __name__ == '__main__':
    main()
