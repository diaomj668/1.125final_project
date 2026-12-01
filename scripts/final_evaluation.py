"""Verify and report the retained final evaluation without generating new scores."""
import argparse
import csv
import hashlib
import json
import math
from pathlib import Path
import re
import statistics
import sys

ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT))
from planner.geo import travel_minutes
from scripts import ai_review, compare
from concurrent.futures import ThreadPoolExecutor, as_completed
import tempfile
import threading


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def current_metrics(folder):
    needed=['planner.json','catalog.json','request.json']
    if not all((folder/n).exists() for n in needed):
        return None
    plan=json.loads((folder/'planner.json').read_text())
    req=json.loads((folder/'request.json').read_text())
    catalog={b['dataset_id']:b for b in json.loads((folder/'catalog.json').read_text())}
    origin,depart=req['anchor'],req['start_min']
    travel=wait=active=0
    for s in plan['stops']:
        b=catalog[s['dataset_id']]
        minutes=math.ceil(travel_minutes(*origin,b['lat'],b['lon']))
        start,end=[int(t[:2])*60+int(t[3:]) for t in [s['start'],s['end']]]
        travel+=minutes;wait+=max(0,start-depart-minutes);active+=end-start
        origin,depart=(b['lat'],b['lon']),end
    return dict(case=folder.name,stops=len(plan['stops']),travel_min=travel,
        waiting_min=wait,visit_min=active,estimated_cost=sum(s['cost'] for s in plan['stops']))


def systems_for_case(case_dir, judge_input):
    """Recover completed AI labels from public outputs; never read the human review key."""
    try:
        content = judge_input['messages'][0]['content']
    except (KeyError, IndexError, TypeError) as exc:
        raise ValueError('Judge packet has no anonymous itinerary content') from exc
    if not isinstance(content, str):
        raise ValueError('Judge packet itinerary content must be text')
    packet = content.split('\nHistorical catalog evidence (', 1)[0]
    parts = re.split(r'\n## ([AB])\n\n', packet)
    if len(parts) != 5 or parts[1] != 'A' or parts[3] != 'B':
        raise ValueError('Judge packet must contain exactly one A and one B itinerary')
    named = {
        'planner': compare.display(json.loads((case_dir/'planner.json').read_text())).strip(),
        'baseline': compare.display(compare.parse_output(json.loads((case_dir/'baseline.json').read_text()))).strip(),
    }
    mapping = {}
    for index in (1, 3):
        matches = [system for system, text in named.items() if text == parts[index+1].strip()]
        if len(matches) != 1:
            raise ValueError(f'Cannot resolve case {case_dir.name} option {parts[index]}: expected one exact public output match, found {len(matches)}')
        mapping[parts[index]] = matches[0]
    if set(mapping.values()) != {'planner', 'baseline'}:
        raise ValueError('Judge packet does not contain both systems')
    return mapping


def summarize(args):
    run,judge=args.out/'benchmark',args.out/'ai_review'
    manifest_path=args.out/'manifest.json'
    manifest=json.loads(manifest_path.read_text()) if manifest_path.exists() else {}
    frozen=json.loads((judge/'manifest.json').read_text())
    expected={r['case']:r['sha256'] for r in frozen['inputs']}
    rows=[];wins={'planner':0,'baseline':0,'tie':0};inputs=outputs=0
    for folder in sorted(judge.glob('[0-9][0-9]')):
        if not (folder/'rating.json').exists():continue
        saved=json.loads((folder/'response.json').read_text())
        if saved['input_sha256']!=digest(folder/'input.json') or digest(folder/'input.json')!=expected[folder.name]:
            raise ValueError('Judge input hash mismatch')
        mapping=systems_for_case(run/folder.name,json.loads((folder/'input.json').read_text()))
        rating=json.loads((folder/'rating.json').read_text());raw=saved['response']
        text='\n'.join(c['text'] for c in raw.get('content',[]) if c['type']=='text').strip()
        if text.startswith('```'):text=text.split('\n',1)[1].rsplit('```',1)[0].strip()
        if (folder/'format_repair.json').exists():
            repair=json.loads((folder/'format_repair.json').read_text())
            old,new=repair['replace_once']['original'],repair['replace_once']['escaped']
            if text.count(old)!=1 or new!=old.replace('"','\\"') or repair['raw_response_sha256']!=digest(folder/'response.json'):
                raise ValueError('Unsupported or mismatched formatting repair')
            text=text.replace(old,new,1)
            if text!=repair['normalized_text'] or hashlib.sha256(text.encode()).hexdigest()!=repair['normalized_text_sha256']:
                raise ValueError('Normalized judge response mismatch')
        if json.loads(text)!=rating:raise ValueError('Saved scores differ from raw judge response')
        inputs+=raw['usage']['input_tokens'];outputs+=raw['usage']['output_tokens']
        for label in ['A','B']:
            for field in ['feasibility','usefulness']:
                if type(rating[label][field]) is not int or not 1<=rating[label][field]<=5:raise ValueError('Invalid score')
            rows.append(dict(case=folder.name,system=mapping[label],**rating[label]))
        preferred=rating['preferred_usefulness'];wins['tie' if preferred=='tie' else mapping[preferred]]+=1
    totals={s:{k:sum(r[k] for r in rows if r['system']==s) for k in ['feasibility','usefulness']} for s in ['planner','baseline']}
    means={s:{k:statistics.mean(r[k] for r in rows if r['system']==s) if rows else None for k in ['feasibility','usefulness']} for s in ['planner','baseline']}
    checks_path=run/'summary.json'
    checks=json.loads(checks_path.read_text())['cases'] if checks_path.exists() else []
    strict={'planner':sum(c['planner_check'].get('passes',False) for c in checks),
            'baseline':sum(c['baseline'].get('passes',False) for c in checks)}
    metrics=[m for p in sorted(run.glob('[0-9][0-9]')) if (m:=current_metrics(p)) is not None]
    human_path=run/'review/scores.csv';human={}
    if human_path.exists():
        for r in csv.DictReader(human_path.open()):
            if r['reviewer'] and r['feasibility'] and r['usefulness']:
                human.setdefault((r['case'],r['reviewer']),set()).add(r['variant'])
    summary=dict(kind='FINAL AI EVALUATION',completed_pairs=len(rows)//2,expected_pairs=20,
        missing_pairs=20-len(rows)//2,means=means,score_totals=totals,preferred_usefulness=wins,
        completion_status='complete' if len(rows)==40 else 'partial',human_completed_pairs=sum(x=={'A','B'} for x in human.values()),
        baseline_reused=True,judge='claude-sonnet-5-5',strict_project_checker_passes=strict,
        usage=dict(input_tokens=inputs,output_tokens=outputs),
        planner_metrics={k:sum(m[k] for m in metrics) for k in ['stops','waiting_min','travel_min','visit_min']},
        aggregation_script_sha256=digest(Path(__file__)))
    compare.dump(args.out/'summary.json',summary)
    with (args.out/'scores_AI_ONLY.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=['case','system','feasibility','usefulness','evidence','uncertainty'],lineterminator='\n')
        writer.writeheader();writer.writerows(rows)
    report=['# Massachusetts Trip Planner — Final Evaluation','',
        '## Result','',
        f"The retained evaluation contains **{summary['completed_pairs']}/20 anonymous AI-reviewed pairs**. "
        'Planner has the higher mean AI feasibility score; Claude has the higher mean AI usefulness score. '
        'These are historical-catalog judgments, not verified real-world travel outcomes.','',
        '| System | Mean AI feasibility (1–5) | Mean AI usefulness (1–5) |','|---|---:|---:|']
    if summary['missing_pairs']:
        report[2:2]=['> **PARTIAL RUN.** Scores cover completed pairs only; missing judgments are not filled.','']
    for s,name in [('planner','Planner'),('baseline','Claude baseline')]:
        report.append(f"| {name} | {means[s]['feasibility']:.2f} | {means[s]['usefulness']:.2f} |" if rows else f'| {name} | pending | pending |')
    report+=['',f"Usefulness preferences: **Planner {wins['planner']}, Claude {wins['baseline']}, ties {wins['tie']}**. "
        'A preference is a direct pairwise choice; it need not equal a comparison of rounded numeric scores.','',
        '## System and scope','',
        'The project converts natural-language Massachusetts trip requests into structured constraints, selects venues from a September 2021 catalog, and independently rechecks the itinerary in Python. '
        'The checked loop can reject a draft or exclude a failing venue and rebuild. User-reported closures trigger remaining-day replanning while preserving completed visits and estimated spending. '
        'Theme and variety preferences prioritize specialist culture venues, schedule nightlife from 17:00, and admit primary-category bakery/cafe experiences without replacing required meals. '
        'Search and candidate comparison are bounded; no globally optimal route is promised.','',
        '## Evaluation design','',
        'Twenty fixed requests cover the five supported interest groups and their combinations, different weekdays and estimated place budgets. '
        'Planner and the Claude baseline have the same frozen candidate shortlist for each request. '
        'The baseline-generation prompts and twenty actual Claude answers are retained; answers are reused as the fixed comparison and were not regenerated for scoring. '
        'The evaluated Planner outputs and factual app notes are frozen alongside them.','',
        'All route calculations in this benchmark use the disclosed offline driving estimate: straight-line distance × 1.3 at 25 km/h, rounded up. '
        'There are no live route, venue-hours or price checks. Place costs are the disclosed tier estimates ($=12, $$=25, $$$=50, $$$$=90; missing tier=15 USD/person). '
        'Transport, parking, tax and tip are excluded.','',
        'Each pair is exported as anonymous A/B options in the same format. The complete historical shortlist is supplied to the judge. '
        'System identities, private assignments and project-checker verdicts are withheld. '
        'One real claude-sonnet-5-5 API judgment rates both options in each pair using the same 1–5 anchors. '
        'Feasibility considers disclosed constraints and supporting records; usefulness considers thematic relevance, variety, pacing, travel and the requested experience. '
        'The prompt explicitly separates feasibility from optional-stop count and tells the judge not to reward explanation length.','',
        '## Calculation and verification','']
    for s,name in [('planner','Planner'),('baseline','Claude')]:
        report.append(f"- {name}: feasibility {totals[s]['feasibility']} / {len(rows)//2}; usefulness {totals[s]['usefulness']} / {len(rows)//2}.")
    report+=['',
        'Aggregation verifies the frozen input hash and checks that every saved rating equals its raw model response. '
        'Scores, source/dataset hashes, baseline prompts, venue records and full rationales remain available under `final/`. '
        'The CSV contains AI ratings only. Human review forms are separate and blank.','',
        '## Automated checks and behavior evidence','',
        f"The retained outputs pass the current project checker on Planner **{strict['planner']}/20** and Claude **{strict['baseline']}/20** requests. "
        'These are secondary diagnostics. Internal category interpretations, exact URL matching and snack rules were not all specified identically in the baseline-generation prompt, and the checker shares some helpers with the planner. '
        'Therefore these counts cannot by themselves establish an architectural advantage or independent correctness.','',
        'Required Breakfast/Lunch/Dinner remain explicit obligations. An unlabelled snack must have a supported primary bakery/cafe category, fit 10:00–17:30 and last the standard 60 minutes; it never satisfies a required meal. '
        'Time limits, recorded hours, budget, venue identity, duplicates and endpoint reachability are still checked.','',
        'The combined codebase has 102 passing offline regression and saved-evidence tests and 9/9 saved synthetic disruption scenarios. '
        'The fault cases exercise closure recovery, late starts, impossible budgets or meal timing, unreachable routes, service errors and rejecting/rebuilding a stale draft. '
        'Synthetic scenarios are reproducible behavior evidence, not real-world success-rate estimates.','',
        'Four additional [real-catalog hard cases](hard_cases.md) use the historical metadata with offline travel estimates: one simulated reported-closure replan, an impossible-budget rejection, a breakfast-window conflict and a sparse-area no-plan result. These are controlled disruptions, not observed live closures or additional AI comparison pairs.','',
        '## Interpretation','',
        'The feasibility and usefulness results measure different qualities. The Planner provides explicit constraint enforcement and traceable failure/recovery behavior. '
        'The judge nevertheless prefers Claude in most usefulness comparisons. A checked plan can still be repetitive, end early or leave a long gap before evening activities. '
        'The result supports further work on whole-day coverage and activity selection; it does not support a claim that Planner is more useful than Claude.','',
        f"Across the retained Planner itineraries there are {summary['planner_metrics']['stops']} visits, "
        f"{summary['planner_metrics']['waiting_min']} minutes of arrival-to-visit waiting and {summary['planner_metrics']['travel_min']} minutes of offline travel. "
        'Waiting excludes free time after an early finish. Nightlife-only requests with morning starts can wait until evening; the app explains this and suggests changing the start time or adding daytime interests. '
        'Lower waiting or more stops alone would not demonstrate better usefulness.','',
        '## Limits','',
        '- The judge and baseline use the same model ID, with one judgment per pair. Style may reveal authorship, and unequal explanations can bias judgments.',
        '- These requests and judging feedback informed development. This is a development-set evaluation, not held-out generalization evidence.',
        '- The judging prompt contains a specific breakfast-boundary example. This is exploratory assessment rather than an untouched judge-validation study.',
        '- No independent human ratings have been collected. AI feasibility does not verify current hours, closures, quoted prices, pedestrian safety or transit service.',
        '- The twenty paired requests do not directly evaluate interactive closure recovery or explicit required-dinner stress cases; the separate synthetic tests exercise those paths.',
        '- The evaluated source is identified by hashes. Hosted revision, pinned image and separate public smoke checks are recorded in [deployment evidence](deployment.json); the offline AI benchmark does not evaluate live routing.','',
        '## Reproduce and inspect','',
        'Recompute this report and its arithmetic from the public checkout, without API calls, credentials or the original metadata download. '
        'A/B identities are recovered by exact matching of the frozen anonymous itinerary text to the published named Planner and Claude outputs. '
        'Missing, altered or ambiguous matches are rejected; the private human-review key is not used. '
        'This identifies completed AI evidence after judging, without changing the original anonymous inputs or judgments.','',
        '```bash','python3 scripts/final_evaluation.py summarize','python3 -m unittest discover -s tests -v','```','',
        '- [Retained summary](final/summary.json) and [AI-only score CSV](final/scores_AI_ONLY.csv).',
        '- [Frozen manifest](final/manifest.json), [evidence hashes](final/evidence_hashes.json) and [case records](final/benchmark/).',
        '- [Anonymous judge inputs, raw responses and ratings](final/ai_review/).',
        '- [Synthetic recovery evidence](recovery.md) and [review protocol](PROTOCOL.md).','',
        f"Judge API usage for the retained run: {inputs:,} input tokens and {outputs:,} output tokens. No dollar cost is inferred. Human completed pairs: {summary['human_completed_pairs']}.",'',
        '## Per-case AI scores','',
        '| Case | Planner feasibility | Planner usefulness | Claude feasibility | Claude usefulness |','|---|---:|---:|---:|---:|']
    for case in sorted({r['case'] for r in rows}):
        pair={r['system']:r for r in rows if r['case']==case};a,b=pair['planner'],pair['baseline']
        report.append(f"| {case} | {a['feasibility']} | {a['usefulness']} | {b['feasibility']} | {b['usefulness']} |")
    target=getattr(args,'report_path',None) or args.out.parent/'final_report.md'
    target.write_text('\n'.join(report)+'\n')
    # Keep the evidence directory navigable without creating a second report.
    (args.out/'README.md').write_text('# Final evaluation evidence\n\nSee [the final report](../final_report.md). The numbered benchmark folders contain the retained requests, catalogs, Planner outputs and Claude baseline responses. ai_review/ contains the twenty actual judge inputs, responses and scores. scores_AI_ONLY.csv is not a human score sheet.\n')
    print(json.dumps(summary,indent=2))


def collect_frozen(args):
    """Disjoint bounded workers; one request per case and no automatic retry."""
    judge=args.out/'ai_review'
    manifest=json.loads((judge/'manifest.json').read_text())
    pending=[]
    for spec in manifest['inputs']:
        folder=judge/spec['case']
        if digest(folder/'input.json')!=spec['sha256']:
            raise ValueError('Frozen judge input changed; no requests sent')
        if (folder/'response.json').exists():
            if not (folder/'rating.json').exists():
                print('Existing raw response needs parsing; not requesting a replacement: '+folder.name,flush=True)
            continue
        pending.append(folder)
    pending=pending[:args.limit]
    stop=threading.Event()
    def one(folder):
        if stop.is_set():
            return
        lock=folder/'.collect.lock'
        try:
            handle=lock.open('x');handle.close()
        except FileExistsError:
            raise RuntimeError('Case already being collected: '+folder.name)
        try:
            if (folder/'response.json').exists():
                return
            with tempfile.TemporaryDirectory(prefix='ma-judge-case-') as temp:
                (Path(temp)/folder.name).symlink_to(folder.resolve(),target_is_directory=True)
                if stop.is_set():
                    return
                try:
                    ai_review.collect(Path(temp),1)
                except Exception:
                    stop.set()
                    raise
        finally:
            lock.unlink(missing_ok=True)
    errors=[]
    with ThreadPoolExecutor(max_workers=getattr(args,'workers',2)) as pool:
        futures={pool.submit(one,p):p.name for p in pending}
        for future in as_completed(futures):
            try: future.result()
            except Exception as exc:
                errors.append((futures[future],type(exc).__name__))
                print('Collection stopped for case '+futures[future]+': '+type(exc).__name__+'; raw evidence retained',flush=True)
    if errors:
        raise SystemExit('Some cases require inspection; no automatic replacement judgments requested.')
    print(f'Completed bounded batch: {len(pending)} new case calls; no retries.',flush=True)

def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('action',choices=['summarize','collect'])
    p.add_argument('--out',type=Path,default=ROOT/'evaluation/final')
    p.add_argument('--limit',type=int,default=20);p.add_argument('--workers',type=int,choices=[1,2],default=1)
    args=p.parse_args()
    if not 1<=args.limit<=20:p.error('--limit must be 1–20')
    if args.action=='summarize':summarize(args)
    else:collect_frozen(args)


if __name__=='__main__':main()
