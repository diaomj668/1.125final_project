"""Generate final comparison tables from collected evidence; never invent ratings."""
import argparse
from collections import Counter
import csv
import json
from pathlib import Path
import statistics


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--root',type=Path,default=Path('evaluation/benchmark'))
    p.add_argument('--out',type=Path,default=Path('evaluation/final_report.md'))
    args=p.parse_args(); summaries={}; case_rows=[]
    for track in ('plain','grounded'):
        run=args.root/track; value=json.loads((run/'summary.json').read_text())
        cases=value['cases']; usage=Counter(); times=[]; models=set(); reasons=Counter()
        for file in sorted(run.glob('*/baseline.json')):
            raw=json.loads(file.read_text())
            if raw.get('returned_model'): models.add(raw['returned_model'])
            if raw.get('elapsed_seconds') is not None: times.append(raw['elapsed_seconds'])
            reasons[raw.get('stop_reason',raw.get('status','unknown'))]+=1
            for key in ('input_tokens','output_tokens','cache_read_input_tokens','cache_creation_input_tokens'):
                usage[key]+=raw.get('usage',{}).get(key,0)
        stats=dict(cases=len(cases),collected=sum(c['baseline']['status']!='not_collected' for c in cases),
            planner_plans=sum(c['planner_status']=='planned' for c in cases),
            planner_strict_pass=sum(bool(c.get('planner_check',{}).get('passes')) for c in cases),
            planner_disclosed_pass=sum(bool(c.get('planner_check',{}).get('disclosed_constraints_pass')) for c in cases),
            baseline_generated=sum(c['baseline']['status'] in ('checked','unmatched_records') for c in cases),
            baseline_no_plan=sum(c['baseline']['status']=='no_plan' for c in cases),
            baseline_strict_pass=sum(bool(c['baseline'].get('passes')) for c in cases),
            baseline_disclosed_pass=sum(bool(c['baseline'].get('disclosed_constraints_pass')) for c in cases),
            plans_with_unlabelled_food=sum(bool(c['baseline'].get('unlabelled_food_stops')) for c in cases),
            baseline_statuses=dict(Counter(c['baseline']['status'] for c in cases)), models=sorted(models),
            stop_reasons=dict(reasons),token_usage=dict(usage),
            mean_latency_seconds=round(statistics.mean(times),2) if times else None,
            median_latency_seconds=round(statistics.median(times),2) if times else None,
            complete_human_pairs=value['completed_human_pairs'])
        rule_counts=Counter(); common_counts=Counter()
        for c in cases:
            b=c['baseline'];rule_counts.update({v['rule'] for v in b.get('violations',[])})
            common_counts.update({v['rule'] for v in b.get('disclosed_constraint_violations',[])})
            case_rows.append(dict(track=track,case=c['case'],planner_status=c['planner_status'],
                planner_strict_pass=c.get('planner_check',{}).get('passes',False),baseline_status=b['status'],
                baseline_strict_pass=b.get('passes',False),baseline_disclosed_pass=b.get('disclosed_constraints_pass',False),
                strict_rules=';'.join(sorted({v['rule'] for v in b.get('violations',[])})),
                disclosed_rules=';'.join(sorted({v['rule'] for v in b.get('disclosed_constraint_violations',[])}))))
        stats['plans_with_strict_rule']=dict(rule_counts);stats['plans_with_disclosed_rule']=dict(common_counts)
        summaries[track]=stats
    args.out.parent.mkdir(parents=True,exist_ok=True)
    args.out.with_suffix('.json').write_text(json.dumps(summaries,indent=2)+'\n')
    with args.out.with_suffix('.csv').open('w',newline='') as out:
        w=csv.DictWriter(out,fieldnames=case_rows[0].keys(),lineterminator='\n');w.writeheader();w.writerows(case_rows)
    lines=['# Final evaluation evidence', '',
        'Collected November 30, 2026. Single response per request from `claude-sonnet-5-5`. Each track uses the original 20 requests. All routing checks use offline driving estimates against September 2021 records. These are historical-catalog checks, not live feasibility judgments.', '',
        '| Track | Planner itineraries | Planner strict pass | Claude itineraries | Claude no-plan | Claude strict pass | Claude sensitivity-check pass |',
        '|---|---:|---:|---:|---:|---:|---:|']
    for track,s in summaries.items():
        lines.append(f"| {track} | {s['planner_plans']}/{s['cases']} | {s['planner_strict_pass']}/{s['cases']} | {s['baseline_generated']}/{s['cases']} | {s['baseline_no_plan']}/{s['cases']} | {s['baseline_strict_pass']}/{s['cases']} | {s['baseline_disclosed_pass']}/{s['cases']} |")
    lines += ['', '## Interpretation', '',
        'The request-only baseline declined to invent a plan without venue records. That is a cautious no-plan outcome, not evidence of hallucination and not a controlled demonstration of architectural superiority. The planner had a catalog in this track.', '',
        'The grounded track controls catalog access. Both systems use the same preselected shortlist. Strict checks include internal meal/category policy, exact URL equality and interest mappings, which the frozen prompts did not fully describe. To avoid overstating failures, the post-hoc sensitivity-check column separately checks the supplied time, duration, travel, price, budget, quality, area and meal-window/repetition rules. It excludes internal category/interest mappings and exact URL-string policy. It checks explicit meal labels but leaves unlabeled snack/food stops unverified, because the frozen prompt allowed an empty meal field without spelling out its food-stop meaning. This sensitivity column is not a fully verified itinerary rate and is not the primary result. Both columns remain automated checks from the project, not independent judgments.', '',
        'Grounded plans with unlabeled food stops: '+str(summaries['grounded']['plans_with_unlabelled_food'])+'. Their meal interpretation needs independent review.', '',
        'No useful-trip superiority claim follows from validity alone: a one-stop plan can pass while being less useful than a fuller plan. Independent human feasibility and usefulness ratings remain pending. The exported forms have no prefilled scores.', '',
        '## Strict-rule findings', '', '| Rule | Grounded Claude plans with this flag |','|---|---:|']
    lines += [f'| {rule} | {count} |' for rule,count in sorted(summaries['grounded']['plans_with_strict_rule'].items())]
    lines += ['', '## API usage', '', '| Track | Input tokens | Output tokens | Mean latency (s) | Median latency (s) |','|---|---:|---:|---:|---:|']
    for track,s in summaries.items():
        u=s['token_usage'];lines.append(f"| {track} | {u.get('input_tokens',0):,} | {u.get('output_tokens',0):,} | {s['mean_latency_seconds']} | {s['median_latency_seconds']} |")
    lines += ['', 'Raw token usage includes separate cache counters in the JSON. Actual billed cost should be read from the Claude account, not inferred from an unverified model rate. Two initial setup requests returned HTTP 400 because the model deprecated temperature. Their records are preserved as collection_setup_error.json; no text generation occurred. The successful generations omit temperature and use the model default.', '',
        '## Independent review and reproducibility', '',
        'Human completed pairs: '+str(sum(s['complete_human_pairs'] for s in summaries.values()))+'. Reviewer bundles are in deliverables/review-plain.zip and deliverables/review-grounded.zip. The private identity keys stay outside Git. Do not give reviewers the named planner/baseline outputs or private keys.', '',
        'Run compare.py summarize for each track, then report_results.py after importing actual human CSVs. Frozen requests, prompts, candidate catalogs, model responses and per-case flags support reproduction. Model variability, live routing, chat parsing accuracy and current venue availability are outside this benchmark.', '',
        'Synthetic recovery evidence is separate: 9/9 deliberate disruption/fault-injection scenarios. The automated test suite passed in fresh local and Docker environments. This does not convert synthetic cases into real-world success-rate evidence.']
    ai_path=args.root.parent/'ai_review_grounded_v2/summary.json'
    if ai_path.exists():
        ai=json.loads(ai_path.read_text())
        lines+=['', '## Separate blinded AI review (not human ratings)', '',
                f"An external Claude API judge rated {ai['completed_pairs']}/20 shared-catalog A/B pairs without system identities or checker verdicts. It used the same model ID as the baseline; this is not an independent model-family or human assessment.", '',
                '| System | Mean AI feasibility (1–5) | Mean AI usefulness (1–5) |', '|---|---:|---:|']
        for name in ('planner','baseline'):
            m=ai['means'][name];lines.append(f"| {name} | {m['feasibility']} | {m['usefulness']} |")
        w=ai['preferred_usefulness'];lines+=['', f"Usefulness preferences: planner {w['planner']}, baseline {w['baseline']}, ties {w['tie']}. These are model preferences, not human votes or real-trip success rates.", '',
            'Current judging instructions require each labelled meal to fit entirely within its window, separate feasibility from pacing, and avoid rewarding explanation length. The prompt includes a known breakfast-boundary example, so this is exploratory AI review rather than a held-out judge validation. See [current AI ratings, methods and limitations](ai_review_grounded_v2/REPORT.md). Human sheets remain untouched; the rated itineraries are the original frozen benchmark, not the later recovery revision.']
        summaries['ai_review']=ai
        args.out.with_suffix('.json').write_text(json.dumps(summaries,indent=2)+'\n')
    args.out.write_text('\n'.join(lines)+'\n')
    print(json.dumps(summaries,indent=2))


if __name__=='__main__':main()
