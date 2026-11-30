"""Update a local Compose service while preserving its project and data mount."""
import getpass
import json
import os
from pathlib import Path
import subprocess


def configure(variable, prompt, runtime=None):
    runtime = Path(runtime) if runtime else Path(__file__).resolve().parents[1]
    if not (runtime / 'compose.yaml').is_file():
        raise SystemExit('compose.yaml is missing beside the configuration script.')
    key = getpass.getpass(prompt).strip()
    if not key:
        raise SystemExit('No key entered; nothing changed.')
    found = subprocess.run(['docker', 'ps', '-q', '--filter',
        'label=com.docker.compose.project.working_dir=' + str(runtime), '--filter',
        'label=com.docker.compose.service=planner'], capture_output=True, text=True, check=True)
    ids = found.stdout.strip().splitlines()
    if len(ids) != 1:
        raise SystemExit('Expected exactly one running planner for this folder; nothing changed.')
    inspection = subprocess.run(['docker', 'inspect', ids[0]], capture_output=True, text=True, check=True)
    settings = json.loads(inspection.stdout)[0]
    project = settings['Config'].get('Labels', {}).get('com.docker.compose.project')
    mounts = [m for m in settings.get('Mounts', []) if m.get('Destination') == '/app/data/raw']
    if not project or len(mounts) != 1 or not mounts[0].get('Source'):
        raise SystemExit('Could not identify the existing Compose project and data mount; nothing changed.')
    env = os.environ.copy()
    for item in settings['Config'].get('Env', []):
        name, _, value = item.partition('=')
        if name in ('ANTHROPIC_API_KEY', 'ANTHROPIC_MODEL', 'ANTHROPIC_BASE_URL',
                    'GOOGLE_MAPS_API_KEY', 'GOOGLE_MAPS_BROWSER_KEY'):
            env[name] = value
    env['PLANNER_DATA_DIR'] = mounts[0]['Source']
    env[variable] = key
    subprocess.run(['docker', 'compose', '-p', project, 'up', '-d', '--build', '--no-deps', 'planner'],
                   cwd=runtime, env=env, check=True)
    print('Google key configured for the existing local planner. Refresh its page. Cloud Run settings were not changed.')
