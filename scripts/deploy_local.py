"""Run this checkout in Docker and refresh its temporary public demo URL.

Credentials stay in process/container environment variables. A named existing
planner container can supply credentials so no key needs to be pasted or saved.
"""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import time
import urllib.request

ROOT = Path(__file__).resolve().parents[1]


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('--data', type=Path, default=ROOT/'data/raw')
    p.add_argument('--project', default='mit125-trip-planner')
    p.add_argument('--reuse-container', help='Read configured service credentials from this existing container, without printing them')
    args = p.parse_args()
    data = args.data.resolve()
    if not (data/'meta-Massachusetts.json.gz').is_file():
        p.error('Metadata file missing. Supply --data with the directory containing meta-Massachusetts.json.gz.')
    env = os.environ.copy()
    if args.reuse_container:
        found = subprocess.run(['docker','inspect',args.reuse_container],capture_output=True,text=True,check=True)
        settings = dict(x.split('=',1) for x in json.loads(found.stdout)[0]['Config'].get('Env',[]) if '=' in x)
        for name in ('ANTHROPIC_API_KEY','ANTHROPIC_MODEL','ANTHROPIC_BASE_URL','GOOGLE_MAPS_API_KEY','GOOGLE_MAPS_BROWSER_KEY'):
            if not env.get(name) and settings.get(name): env[name] = settings[name]
    env['PLANNER_DATA_DIR'] = str(data)
    command = ['docker','compose','-p',args.project,'--profile','share']
    subprocess.run(command+['up','-d','--build'],cwd=ROOT,env=env,check=True)
    url = None
    for _ in range(30):
        logs = subprocess.run(command+['logs','--no-color','--tail','100','tunnel'],cwd=ROOT,env=env,capture_output=True,text=True,check=True)
        matches = re.findall(r'https://[a-z0-9-]+\.trycloudflare\.com',logs.stdout+logs.stderr)
        if matches:
            url = matches[-1]
            try:
                with urllib.request.urlopen(url,timeout=8) as response:
                    html=response.read().decode(errors='replace')
                if 'recoveryReport' in html and 'Meals to include' in html: break
            except OSError: pass
        time.sleep(1)
    else: raise SystemExit('Containers started but the new public page could not yet be verified. Inspect docker compose logs.')
    # The tunnel is already public. Update only this repository's documented demo link.
    readme = ROOT/'README.md'
    text = readme.read_text()
    text = re.sub(r'https://[a-z0-9-]+\.trycloudflare\.com/?', url+'/',text)
    readme.write_text(text)
    report = dict(public_url=url, local_url='http://127.0.0.1:8000',
                  source='This checkout, built into Docker image', credentials='Inherited in memory; no secrets saved to this report',
                  temporary_url=True)
    (ROOT/'evaluation/local_deployment.json').write_text(json.dumps(report,indent=2)+'\n')
    print('Verified current public demo:',url)
    print('Local demo: http://127.0.0.1:8000')


if __name__ == '__main__': main()
