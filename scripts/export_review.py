"""Build self-contained reviewer HTML/CSV bundles without revealing A/B identities."""
import argparse
import csv
import html
import json
from pathlib import Path
import re
import zipfile


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--run',type=Path,required=True)
    p.add_argument('--out',type=Path,required=True)
    args=p.parse_args(); review=args.run/'review'
    packets=[]
    for file in sorted(review.glob('[0-9][0-9].md')):
        source=file.read_text()
        parts=re.split(r'\n## ([AB])\n\n',source)
        if len(parts)!=5: raise SystemExit('Unexpected review packet structure')
        prompt=parts[0].split('\n\n',1)[-1].split('Return JSON only,',1)[0].strip()
        catalog_path=args.run/file.stem/'catalog.json'
        catalog_html=''
        if catalog_path.exists():
            # Both options share the same evidence; never include the identity key.
            records=json.loads(catalog_path.read_text())
            catalog_html='<details><summary>Shared historical catalog evidence (September 2021)</summary><pre>'+html.escape(json.dumps(records,ensure_ascii=False,indent=2))+'</pre></details>'
        choices=[]
        for offset in (1,3):
            label,content=parts[offset],parts[offset+1]
            choices.append(f'<article><h3>Option {label}</h3><pre>{html.escape(content.strip())}</pre><div class="ratings"><label>Feasibility<select data-field="feasibility"><option value="">Unrated</option>'+''.join(f'<option>{n}</option>' for n in range(1,6))+'</select></label><label>Usefulness<select data-field="usefulness"><option value="">Unrated</option>'+''.join(f'<option>{n}</option>' for n in range(1,6))+'</select></label></div><label>Evidence, sources, check date and uncertainty<textarea data-field="evidence" rows="3"></textarea></label><label>Minutes spent<input data-field="minutes_spent" type="number" min="0"></label></article>')
        packets.append(f'<section data-case="{file.stem}"><h2>Case {file.stem}</h2><pre>{html.escape(prompt)}</pre>{catalog_html}<div class="pair">'+''.join(choices)+'</div></section>')
    doc='''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>Independent itinerary review</title>
<style>body{font:16px/1.6 system-ui;color:#173d3c;background:#f4f7f6;margin:0}main{max-width:1200px;margin:40px auto;padding:20px}section,header{background:white;padding:24px;margin-bottom:24px;border-radius:12px}.pair{display:grid;grid-template-columns:1fr 1fr;gap:28px}article{min-width:0}pre{white-space:pre-wrap;overflow-wrap:anywhere;font:14px/1.7 system-ui;border-top:1px solid #ddd;padding-top:16px}.ratings{display:flex;gap:20px}label{display:block;margin:12px 0}textarea{width:100%;box-sizing:border-box}input,textarea,select{font:inherit;border:1px solid #bccdca;border-radius:6px;padding:8px}button{background:#0d7377;color:white;padding:12px 20px;border:0;border-radius:8px;cursor:pointer}.save{position:sticky;bottom:0;background:white;padding:16px;border-top:1px solid #ddd}@media(max-width:760px){.pair{grid-template-columns:1fr}}</style>
<main><header><h1>Independent itinerary review</h1><p>Rate the anonymous options independently. Do not inspect system identities or source code before reviewing. Both options use the same request. No personal information is required: choose a reviewer alias.</p><label>Reviewer alias <input id="reviewer" placeholder="Reviewer 1"></label><p>Feasibility: 1 = major constraint failures, 3 = plausible but uncertain or needs correction, 5 = evidence supports all checked constraints. Usefulness: 1 = does not serve the request, 3 = usable with several changes, 5 = strong fit.</p><p>Distinguish feasibility against historical records from current-world feasibility. Check venue sources where possible and record dates/links. Missing evidence is unknown, not proof a place is fictional. Prices are estimates. No-plan responses may be an appropriate cautious outcome but provide limited trip usefulness. Leave a score blank if you cannot judge it and explain why.</p><p>Export your CSV before closing the page. Ratings stay in this page's memory and are never sent to a server.</p></header>'''+''.join(packets)+r'''<div class="save"><button id="export">Download ratings CSV</button> <span id="message" role="status"></span></div></main>
<script>document.getElementById('export').onclick=function(){const reviewer=document.getElementById('reviewer').value.trim();if(!reviewer){document.getElementById('message').textContent='Enter a reviewer alias first.';return;}const rows=[['case','variant','reviewer','feasibility','usefulness','evidence','minutes_spent']];document.querySelectorAll('[data-case]').forEach(s=>s.querySelectorAll('article').forEach((a,i)=>{const val=n=>a.querySelector('[data-field="'+n+'"]').value;rows.push([s.dataset.case,i===0?'A':'B',reviewer,val('feasibility'),val('usefulness'),val('evidence'),val('minutes_spent')]);}));const escape=v=>'"'+String(v).replaceAll('"','""')+'"';const csv=rows.map(r=>r.map(escape).join(',')).join('\r\n');const url=URL.createObjectURL(new Blob([csv],{type:'text/csv;charset=utf-8'}));const a=document.createElement('a');a.href=url;a.download='scores-'+reviewer.replace(/[^a-z0-9_-]/gi,'_')+'.csv';a.click();URL.revokeObjectURL(url);document.getElementById('message').textContent='CSV exported. Return it to the researcher.';};</script></html>'''
    args.out.mkdir(parents=True,exist_ok=True)
    (review/'index.html').write_text(doc)
    (review/'README.md').write_text('# Independent review\n\nOpen index.html locally in a browser. Use an alias, enter ratings and evidence, then download CSV before closing. No ratings are prefilled. Return the CSV to the project owner. Do not inspect the A/B key or system outputs while rating.\n')
    track=args.run.name
    with zipfile.ZipFile(args.out/f'review-{track}.zip','w',zipfile.ZIP_DEFLATED) as bundle:
        for file in sorted(review.iterdir()):
            if file.is_file(): bundle.write(file,arcname=f'review-{track}/{file.name}')
    print(f'Exported {len(packets)} anonymous pairs and HTML rating form: {args.out}/review-{track}.zip')


if __name__=='__main__':main()
