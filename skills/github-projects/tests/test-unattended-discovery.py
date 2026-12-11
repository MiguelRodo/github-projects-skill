#!/usr/bin/env python3
"""Real preflight/executor/launcher integration using synthetic providers only."""
import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile

sys.dont_write_bytecode = True
HERE = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location('fixtures', HERE / 'test-queue-execute.py')
fixtures = importlib.util.module_from_spec(spec)
spec.loader.exec_module(fixtures)
SCRIPTS = HERE.parent / 'scripts'
LAUNCHER = os.environ.get('PJ_TEST_LAUNCHER')

WRAPPER = r'''#!/usr/bin/env python3
import json, os, re, sys
from pathlib import Path
base = Path(os.environ['BATCH_ROOT'])
batch = json.loads((base / 'batch.json').read_text())
args = sys.argv[1:]
if args[:2] == ['issue', 'list']:
    print(json.dumps([{'number': int(n), 'url': 'https://example.invalid/'+n,
                      'labels': [{'name': 'pj:implement-chat'}]} for n in batch]))
    sys.exit(0)
number = None
for arg in args:
    match = re.search(r'/issues/(\d+)|^issue=(\d+)$', arg)
    if match:
        number = match[1] or match[2]
if '--issue' in args:
    number = args[args.index('--issue')+1]
if number in batch:
    (base / 'active').write_text(number)
else:
    number = (base / 'active').read_text() if (base / 'active').exists() else next(iter(batch))
scenario = batch[number]
os.environ.update(QUEUE_STATE=str(base / (number+'.json')), QUEUE_SCENARIO=scenario,
                  GH_WRITE_LOG=str(base / (number+'-gh.log')),
                  PROJECTS_WRITE_LOG=str(base / (number+'-projects.log')))
if args[:2] == ['api', 'graphql']:
    if scenario == 'provider_fail':
        sys.exit('synthetic permission failure')
    projects = [38, 39] if scenario == 'ambiguous' else []
    print(json.dumps({'data': {'repository': {'issue': {'id': 'I'+number, 'projectItems': {
        'nodes': [{'id': 'ITEM'+str(n), 'project': {'id':'P'+str(n), 'number':n,
                   'owner': {'login':'octo'}}} for n in projects],
        'pageInfo': {'hasNextPage':False}}}}}}))
    sys.exit(0)
source = (base / ('fake_projects.py' if Path(sys.argv[0]).name == 'projects' else 'fake_gh.py')).read_text()
source = source.replace('42', number)
if scenario in {'ambiguous', 'prose'}:
    source = source.replace('"needs_agent", "handoff_stale"', '"needs_agent", "handoff_stale", "ambiguous", "prose"')
if scenario == 'malformed':
    source = source.replace('+ json.dumps(envelope)', '+ "{broken"')
if scenario == 'edited':
    source = source.replace('"updated_at": "2026-09-16T12:00:00Z"', '"updated_at": "2026-09-17T12:00:00Z"')
if scenario == 'target_mismatch':
    source = source.replace('"issue": '+number+',', '"issue": 999,')
if scenario == 'invalid':
    source = source.replace('"shape": shape,', '"shape": "bad",')
exec(compile(source, '<synthetic-provider>', 'exec'))
'''

with tempfile.TemporaryDirectory() as raw:
    tmp = Path(raw)
    workspace = tmp / 'workspace'
    root = workspace / 'issues'
    contract = root / '.projects/project.md'
    contract.parent.mkdir(parents=True)
    contract.write_text(fixtures.CONTRACT + '\n| Routing | membership |\n| Privacy | public |\n| Owner type | user |\n')
    (tmp / 'fake_gh.py').write_text(fixtures.FAKE_GH)
    (tmp / 'fake_projects.py').write_text(fixtures.FAKE_PROJECTS)
    for tool in ('gh', 'projects'):
        path = tmp / tool
        path.write_text(WRAPPER)
        path.chmod(0o755)
    env = os.environ | {'BATCH_ROOT': str(tmp), 'PROJECTS_GH_BIN': str(tmp / 'gh'),
        'PROJECTS_BIN': str(tmp / 'projects'), 'PJ_WORKSPACE':str(workspace),
        'PJ_QUEUE_PREFLIGHT_SCRIPT': str(SCRIPTS / 'queue-preflight.sh'),
        'PJ_QUEUE_EXECUTE_SCRIPT': str(SCRIPTS / 'queue-execute.py'),
        'PJ_DEFAULT_BACKEND': 'invalid', 'HOME': str(tmp), 'XDG_CONFIG_HOME': str(tmp / 'config')}

    def reset(scenarios):
        batch = {str(41+i): scenario for i, scenario in enumerate(scenarios)}
        (tmp / 'batch.json').write_text(json.dumps(batch))
        (tmp / 'active').unlink(missing_ok=True)
        for number, scenario in batch.items():
            (tmp / (number+'.json')).write_text(json.dumps(fixtures.initial_state(scenario)))
            for suffix in ('-gh.log', '-projects.log'):
                (tmp / (number+suffix)).write_text('')
        return batch

    def run(unattended=True, launcher=False):
        if launcher:
            command = ['bash', LAUNCHER, '-i', '--agent', 'never']
        else:
            command = ['bash', str(SCRIPTS / 'queue-preflight.sh'), '--workspace', str(workspace)]
            if unattended:
                command += ['--unattended']
        return subprocess.run(command, env=env, text=True, capture_output=True)

    reset(['happy', 'prose', 'happy'])
    result = run()
    assert result.returncode == 0 and 'skipped\t1\tunresolved_context' in result.stdout, result
    assert [line.split('\t')[2] for line in result.stdout.splitlines() if line.startswith('candidate\t')] == ['41', '43'], result
    result = run(False)
    assert result.returncode != 0 and 'zero or multiple relevant memberships' in result.stderr, result
    for scenario in ('malformed', 'edited', 'target_mismatch', 'provider_fail'):
        reset([scenario])
        result = run()
        assert result.returncode != 0 and 'skipped\t' not in result.stdout, (scenario, result)

    # Two managed Projects make verified multiple memberships ambiguous as well.
    second = workspace / 'second/.projects/project.md'
    second.parent.mkdir(parents=True)
    second.write_text(contract.read_text().replace('| Project number | 38 |', '| Project number | 39 |'))
    reset(['prose', 'ambiguous'])
    result = run()
    assert result.returncode == 0 and result.stdout == 'status\tempty\nskipped\t2\tunresolved_context\n', result
    if LAUNCHER:
        for scenarios, code, counts in [
            (['happy', 'prose', 'happy'], 0, '2 succeeded, 1 skipped, 0 blocked/failed'),
            (['happy', 'ambiguous', 'happy'], 0, '2 succeeded, 1 skipped, 0 blocked/failed'),
            (['prose', 'ambiguous'], 0, '0 succeeded, 2 skipped, 0 blocked/failed'),
            (['before', 'prose', 'after'], 0, '0 succeeded, 3 skipped, 0 blocked/failed'),
            (['field_fail', 'prose', 'happy'], 1, '1 succeeded, 1 skipped, 1 blocked/failed'),
            (['preservation_fail', 'prose', 'happy'], 1, '1 succeeded, 1 skipped, 1 blocked/failed'),
            (['invalid'], 1, '0 succeeded, 0 skipped, 1 blocked/failed')]:
            batch = reset(scenarios)
            result = run(launcher=True)
            assert result.returncode == code and counts in result.stdout, (scenarios, result)
            for number, scenario in batch.items():
                state = json.loads((tmp / (number+'.json')).read_text())
                if scenario == 'happy':
                    assert not state['queued'] and state['membership'] and state['priority'] == 'P1' and state['parent'], state
                if scenario in {'prose', 'ambiguous', 'before', 'after', 'invalid'}:
                    assert state['queued'] and state['open'], state
                    assert not (tmp / (number+'-gh.log')).read_text()
                    assert not (tmp / (number+'-projects.log')).read_text()
            assert not (tmp / 'config').exists()
print('unattended discovery integration passed' + (' through pj' if LAUNCHER else ''))
