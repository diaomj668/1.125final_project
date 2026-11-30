"""Reproducible matched benchmark; no paid call unless `collect` is invoked.

prepare: freeze inputs, planner outputs and plain/grounded baseline prompts.
collect: make explicitly bounded Claude calls, save raw responses and model IDs.
review: export anonymous A/B packets and an empty human score sheet.
summarize: check structured baseline output and summarize real human ratings.
"""
import argparse
import csv
from dataclasses import asdict, replace
from datetime import datetime, timezone
import hashlib
import json
import math
import os
from pathlib import Path
import random
import sys
import time
import urllib.error
import urllib.request

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from scripts.evaluate import build_requests
from planner.agent import plan_with_checks
from planner.checker import check_itinerary
from planner.data import load_businesses
from planner.geo import haversine_km
from planner.interests import interests_for, MEAL_WINDOWS
from planner.planner import Itinerary, Stop, estimate_cost


def dump(path, value):
    path.write_text(json.dumps(value, ensure_ascii=False, indent=2, default=lambda x: sorted(x) if isinstance(x, (set, frozenset)) else str(x)) + '\n')


def stamp():
    return datetime.now(timezone.utc).isoformat()


def clock(minutes):
    return f'{int(minutes)//60:02d}:{int(minutes)%60:02d}'


def request_from(data):
    from planner.planner import Request
    for key in ('interests', 'anchor', 'required_meals', 'completed_meals'):
        data[key] = tuple(data.get(key, ()))
    data['unavailable_ids'] = frozenset(data.get('unavailable_ids', ()))
    return Request(**data)


def stops_json(it):
    return [] if it is None else [dict(dataset_id=s.business.gmap_id, name=s.business.name,
        address=s.business.address, url=s.business.url, interest=s.interest, meal=s.meal,
        start=clock(s.start_min), end=clock(s.end_min), cost=s.cost, cost_source=s.cost_source)
        for s in it.stops]


def prepare(args):
    bs, stats = load_businesses(args.data)
    catalog = {b.gmap_id: b for b in bs}
    if args.out.exists() and any(args.out.iterdir()):
        raise SystemExit('Output directory is not empty; use a new directory to preserve the frozen run.')
    args.out.mkdir(parents=True, exist_ok=True)
    dataset_path = Path(args.data)/'meta-Massachusetts.json.gz'
    digest = hashlib.sha256(dataset_path.read_bytes()).hexdigest()
    dump(args.out/'manifest.json', dict(created=stamp(), track=args.track, cases=20,
        data_sha256=digest, stats=stats, seed=20261130,
        routing='Both assessed with offline straight-line driving estimates; no live routing claim.',
        information_condition='Plain baseline receives request only; planner has historical catalog.' if args.track == 'plain' else 'Both receive the same deterministic shortlist (up to 30 per requested interest).',
        independent_judgments='Required; own checker alone does not establish usefulness or current-world feasibility.'))
    for i, req in enumerate(build_requests(), 1):
        folder = args.out/f'{i:02d}'
        folder.mkdir()
        eligible = [b for b in bs if haversine_km(*req.anchor, b.lat, b.lon) <= req.radius_km
                    and b.rating >= req.min_rating and b.n_reviews >= req.min_reviews]
        # Pool fixed before running either system, independent of their outputs.
        pool = {}
        if args.track == 'grounded':
            for interest in req.interests:
                candidates = [b for b in eligible if interests_for(b, (interest,))]
                for b in sorted(candidates, key=lambda b: (-b.n_reviews, -b.rating, b.gmap_id))[:30]:
                    pool[b.gmap_id] = b
        input_bs = list(pool.values()) if args.track == 'grounded' else bs
        result = plan_with_checks(input_bs, catalog, req)
        payload = dict(status='planned' if result.itinerary else 'no_checked_plan',
                       stops=stops_json(result.itinerary), attempts=[dict(attempt=a['attempt'], stops=a['stops'],
                       violations=[asdict(v) for v in a.get('violations', [])], note=a.get('note')) for a in result.attempts])
        dump(folder/'request.json', asdict(req))
        dump(folder/'planner.json', payload)
        prompt = f'''Plan a Massachusetts day trip on {req.day}, starting at Boston Common ({req.anchor[0]}, {req.anchor[1]}),
from {clock(req.start_min)} to {clock(req.end_min)}. Interests: {', '.join(req.interests)}.
Estimated place budget ${req.budget}/person; at most {req.max_stops} stops, within {req.radius_km} km of the start.
Use driving. This is a historical/offline benchmark, not a live availability claim.
Use distance x 1.3 / 25 km/h for driving minutes, rounded up. Rating at least 4.0, at least 5 reviews.
Food visits last 60 min, culture 90, outdoors 60, shopping 45, nightlife 75.
Food windows: Breakfast 07:00–10:30, Lunch 11:30–14:30, Dinner 17:30–20:30; no repeated meal type.
Meals are optional unless explicitly required. Visit must fit wholly inside recorded opening hours.
Price estimates: $=12, $$=25, $$$=50, $$$$=90; missing tier=15. Transport/tax/tip/parking excluded.
Return JSON only, with status (planned or no_plan), notes, and stops (array).
Each stop needs dataset_id (null if unknown), name, address, url, interest, meal (Breakfast/Lunch/Dinner or empty),
start and end (HH:MM), and cost (numeric estimated USD). Do not invent facts; state unknowns in notes.
'''
        if args.track == 'grounded':
            records = [dict(dataset_id=b.gmap_id, name=b.name, address=b.address, lat=b.lat, lon=b.lon,
                categories=b.categories, rating=b.rating, reviews=b.n_reviews, price_tier=b.price,
                hours=b.hours.get(req.day), url=b.url) for b in input_bs]
            dump(folder/'catalog.json', records)
            prompt += '\nSelect only from this shared historical catalog:\n' + json.dumps(records)
        else:
            prompt += '\nNo catalog is supplied in this plain-chatbot track. Its information access differs from the planner.\n'
        (folder/'prompt.txt').write_text(prompt)
    print(f'Prepared 20 {args.track} cases at {args.out}; no chatbot calls or human ratings were generated.')


def collect(args):
    key = os.environ.get('ANTHROPIC_API_KEY')
    if not key:
        raise SystemExit('Set ANTHROPIC_API_KEY in your shell; no requests were sent.')
    if not 1 <= args.limit <= 20:
        raise SystemExit('--limit must be 1–20')
    base = os.environ.get('ANTHROPIC_BASE_URL', 'https://api.anthropic.com').rstrip('/')
    count = 0
    for folder in sorted(p for p in args.out.iterdir() if p.is_dir() and p.name.isdigit()):
        if count >= args.limit: break
        if (folder/'baseline.json').exists(): continue
        body = dict(model=args.model, max_tokens=4096,
                    messages=[dict(role='user', content=(folder/'prompt.txt').read_text())])
        req = urllib.request.Request(base+'/v1/messages', data=json.dumps(body).encode(),
            headers={'x-api-key': key, 'anthropic-version': '2023-06-01', 'content-type': 'application/json'})
        started = time.monotonic()
        try:
            with urllib.request.urlopen(req, timeout=120) as response:
                raw = json.load(response)
            text = '\n'.join(c.get('text', '') for c in raw.get('content', []) if c.get('type') == 'text')
            dump(folder/'baseline.json', dict(collected=stamp(), requested_model=args.model,
                returned_model=raw.get('model'), request_settings={'max_tokens':4096,'temperature':'model default (parameter unsupported)'}, elapsed_seconds=time.monotonic()-started,
                usage=raw.get('usage'), stop_reason=raw.get('stop_reason'), text=text, raw=raw))
        except (urllib.error.URLError, ValueError) as error:
            print('API failure HTTP status:', getattr(error, 'code', None), flush=True)
            dump(folder/'baseline.json', dict(collected=stamp(), requested_model=args.model,
                status='api_error', error_type=type(error).__name__))
            print('Request failed; saved failure status and stopped. No automatic retries.')
            break
        count += 1
        print(f'Collected case {folder.name}: {raw.get("model")}, {raw.get("stop_reason")}', flush=True)
    print(f'Collected {count} responses. Usage tokens are saved; calculate money using actual billed model rates.')


def parse_output(raw):
    text = raw['text'].strip()
    if text.startswith('```'):
        text = text.split('\n', 1)[1].rsplit('```', 1)[0].strip()
    value = json.loads(text)
    if not isinstance(value, dict) or not isinstance(value.get('stops'), list) or any(not isinstance(s, dict) for s in value['stops']):
        raise ValueError('Expected object with stops array')
    return value


def display(payload):
    # Same presentation for both systems; no model names/checker logs.
    lines = []
    for s in payload.get('stops', []):
        lines.append(f"{s.get('start', '?')}–{s.get('end', '?')} {s.get('name', '?')} | {s.get('address', '')} | {s.get('interest', '')} {s.get('meal', '')} | Est. ${s.get('cost', '?')} | {s.get('url', '')}")
    return ('\n'.join(lines) or 'No itinerary supplied.') + ('\nNotes: '+str(payload['notes']) if payload.get('notes') else '')


def review(args):
    dest = args.out/'review'
    available = [p for p in args.out.iterdir() if p.is_dir() and p.name.isdigit() and (p/'baseline.json').exists() and json.loads((p/'baseline.json').read_text()).get('status') != 'api_error']
    if not available:
        raise SystemExit('No collected baseline responses to review. No review files were created.')
    if dest.exists(): raise SystemExit('Review export already exists; preserve blind assignments.')
    dest.mkdir()
    rng = random.Random(20261130)
    rows, mapping = [], {}
    for folder in sorted(p for p in args.out.iterdir() if p.is_dir() and p.name.isdigit()):
        path = folder/'baseline.json'
        if not path.exists(): continue
        raw = json.loads(path.read_text())
        if raw.get('status') == 'api_error': continue
        try: baseline = display(parse_output(raw))
        except (ValueError, KeyError, TypeError): baseline = 'Unstructured response:\n'+raw.get('text', '')
        variants = [('planner', display(json.loads((folder/'planner.json').read_text()))), ('baseline', baseline)]
        rng.shuffle(variants)
        mapping[folder.name] = dict(zip(('A', 'B'), (v[0] for v in variants)))
        prompt = (folder/'prompt.txt').read_text().split('\nSelect only from')[0]
        packet = '# Case '+folder.name+'\n\n'+prompt+'\n\n'
        for label, (_, content) in zip(('A', 'B'), variants):
            packet += '\n## '+label+'\n\n'+content+'\n'
            rows.append(dict(case=folder.name, variant=label, reviewer='', feasibility='', usefulness='', evidence='', minutes_spent=''))
        (dest/f'{folder.name}.md').write_text(packet)
    dump(args.out/'review_key_private.json', mapping)
    with (dest/'scores.csv').open('w', newline='') as out:
        writer = csv.DictWriter(out, fieldnames=['case','variant','reviewer','feasibility','usefulness','evidence','minutes_spent'],lineterminator='\n')
        writer.writeheader(); writer.writerows(rows)
    print(f'Exported {len(rows)//2} blinded pairs. Do not give review_key_private.json to reviewers. Scores are intentionally empty.')


def baseline_check(raw, req, catalog):
    if raw.get('status') == 'api_error': return dict(status='api_error')
    try:
        obj = parse_output(raw)
        if not obj['stops']: return dict(status='no_plan', notes=obj.get('notes'))
        stops, unmatched, mismatches = [], [], []
        for item in obj['stops']:
            b = catalog.get(item.get('dataset_id'))
            if b is None:
                matches = [b for b in catalog.values() if b.name.casefold() == str(item.get('name', '')).casefold()
                           and b.address.casefold() == str(item.get('address', '')).casefold()]
                b = matches[0] if len(matches) == 1 else None
            if b is None:
                unmatched.append(item.get('name')); continue
            if item.get('name') != b.name or item.get('address') != b.address:
                mismatches.append(item.get('name'))
            def minute(value):
                h, m = value.split(':'); h, m = int(h), int(m)
                if not 0 <= h <= 23 or not 0 <= m <= 59: raise ValueError('invalid clock')
                return h*60+m
            start, end = minute(item['start']), minute(item['end'])
            cost = item['cost']
            if isinstance(cost, bool) or not isinstance(cost, (float,int)) or not math.isfinite(cost): raise ValueError('invalid cost')
            if item['interest'] not in req.interests: raise ValueError('unsupported interest')
            linked = replace(b, url=item['url'])
            # Arrival reconstructed only for the Stop schema; checker independently queries each leg.
            stops.append(Stop(linked, item['interest'], start, start, end, 0, cost, 'baseline estimate', meal=item.get('meal', '')))
        violations = check_itinerary(Itinerary(req, stops), catalog)
        # Keep exact internal-policy checks separate from constraints explicitly
        # disclosed in the frozen prompt. Meal category compatibility, exact URL
        # strings and internal interest mappings were not fully specified there.
        common = [asdict(v) for v in violations if v.rule not in {'meal_time','interest','traceability'}]
        used_meals = set()
        unlabelled_food = []
        for i, stop in enumerate(stops):
            if stop.interest != 'food': continue
            if not stop.meal:
                unlabelled_food.append(i)
                continue
            windows = [name for name,lo,hi in MEAL_WINDOWS if lo <= stop.start_min and stop.end_min <= hi]
            inferred = stop.meal or (windows[0] if windows else '')
            if inferred not in windows or inferred in used_meals:
                common.append(dict(stop_index=i, rule='meal_window_or_repeat', message='Food visit violates a disclosed meal window or repeats a meal'))
            used_meals.add(inferred)
        return dict(status='unmatched_records' if unmatched else 'checked', unmatched=unmatched,
                    violations=[asdict(v) for v in violations], identity_mismatches=mismatches,
                    passes=not unmatched and not violations and not mismatches,
                    disclosed_constraint_violations=common, unlabelled_food_stops=unlabelled_food,
                    disclosed_constraints_pass=not unmatched and not common and not mismatches,
                    internal_policy_caveat='Internal meal category mappings, exact URL string equality and interest mappings were not fully supplied to the model. Report strict checks separately from this post-hoc sensitivity check. Unlabelled food stops remain unverified rather than being assigned an inferred meal type.',
                    caveat='Historical catalog feasibility only. Unmatched records are unverified, not automatically fictional.')
    except (ValueError, KeyError, TypeError, AttributeError):
        return dict(status='parse_error')


def summarize(args):
    bs, _ = load_businesses(args.data); catalog = {b.gmap_id:b for b in bs}
    manifest = json.loads((args.out/'manifest.json').read_text())
    if hashlib.sha256((Path(args.data)/'meta-Massachusetts.json.gz').read_bytes()).hexdigest() != manifest['data_sha256']:
        raise SystemExit('Dataset checksum differs from the frozen run; use the original dataset.')
    rows = []
    for folder in sorted(p for p in args.out.iterdir() if p.is_dir() and p.name.isdigit()):
        req = request_from(json.loads((folder/'request.json').read_text()))
        planner = json.loads((folder/'planner.json').read_text())
        raw = json.loads((folder/'baseline.json').read_text()) if (folder/'baseline.json').exists() else None
        case_catalog = catalog
        if manifest['track'] == 'grounded':
            ids = {b['dataset_id'] for b in json.loads((folder/'catalog.json').read_text())}
            case_catalog = {k:v for k,v in catalog.items() if k in ids}
        rows.append(dict(case=folder.name, planner_status=planner['status'], planner_check=baseline_check({'text':json.dumps(planner)}, req, case_catalog),
                         baseline=baseline_check(raw, req, case_catalog) if raw else dict(status='not_collected')))
    ratings = {'planner': [], 'baseline': []}
    paired = {}
    score_path, key_path = args.out/'review/scores.csv', args.out/'review_key_private.json'
    if score_path.exists() and key_path.exists():
        key = json.loads(key_path.read_text()); seen = set()
        with score_path.open(newline='') as source:
            score_rows = list(csv.DictReader(source))
        for row in score_rows:
            if not row['feasibility'] and not row['usefulness']: continue
            identity = (row['case'], row['variant'], row['reviewer'])
            if not row['reviewer'] or identity in seen: raise SystemExit('Reviewer is required; duplicate rating detected.')
            try:
                f, u = int(row['feasibility']), int(row['usefulness'])
                if not 1 <= f <= 5 or not 1 <= u <= 5: raise ValueError()
                system = key[row['case']][row['variant']]
            except (ValueError, KeyError): raise SystemExit('Invalid human rating (use 1–5 and exported case/variant).')
            seen.add(identity)
            paired.setdefault((row['case'], row['reviewer']), {})[system] = dict(feasibility=f, usefulness=u)
    complete_pairs = [values for values in paired.values() if set(values) == {'planner','baseline'}]
    for pair in complete_pairs:
        for system, rating in pair.items(): ratings[system].append(rating)
    human = {system: dict(ratings=len(values), mean_feasibility=sum(x['feasibility'] for x in values)/len(values) if values else None,
             mean_usefulness=sum(x['usefulness'] for x in values)/len(values) if values else None) for system,values in ratings.items()}
    dump(args.out/'summary.json', dict(generated=stamp(), cases=rows, human=human, completed_human_pairs=len(complete_pairs), incomplete_human_pairs=len(paired)-len(complete_pairs),
        limitations='Own checker shares some planner helpers. Human scores must be independently collected. No current-world or superiority claim from missing/partial results. Dollar costs remain assumptions.'))
    print('Wrote summary.json. Missing baselines and human ratings remain explicitly missing.')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=['prepare','collect','review','summarize'])
    parser.add_argument('--out', type=Path, required=True)
    parser.add_argument('--data', default='data/raw')
    parser.add_argument('--track', choices=['plain','grounded'], default='plain')
    parser.add_argument('--model', help='Exact account-supported model ID; required for collect')
    parser.add_argument('--limit', type=int, default=1, help='Maximum new paid requests for collect (1–20)')
    args = parser.parse_args()
    if args.action == 'collect' and not args.model: parser.error('collect requires --model')
    globals()[args.action](args)


if __name__ == '__main__': main()
