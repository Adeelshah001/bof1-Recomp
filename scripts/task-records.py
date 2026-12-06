"""Generate the roadmap and dashboard from the versioned task records."""
import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = 'agent-docs/tasks.json'


def records(items):
    result = {}
    for row in items:
        task = row['id']
        if task in result or not re.fullmatch(r'[0-9]+(?:\.[0-9]+)*', task):
            raise ValueError(f'Invalid or duplicate task ID {task}')
        if not 0 <= row['progress'] <= 100 or row['revision'] < 1:
            raise ValueError(f'Invalid progress or revision for {task}')
        result[task] = row
    return result


def approved_transition(old, row, approvals):
    payload = json.dumps([old, row], sort_keys=True, ensure_ascii=False).encode()
    digest = hashlib.sha256(payload).hexdigest()
    return any(a.get('sha256') == digest and a.get('reason') and a.get('review') for a in approvals)


def validate(base, tasks, approvals=()):
    for task, old in records(base).items():
        if task not in tasks:
            raise ValueError(f'Missing historical task {task}')
        row = tasks[task]
        if row == old:
            continue
        if row['revision'] != old['revision'] + 1:
            raise ValueError(f'Stale revision for {task}')
        if row['progress'] < old['progress'] or (old['status'] == 'complete' and row['status'] != 'complete'):
            if not approved_transition(old, row, approvals):
                raise ValueError(f'Task {task} needs an owner-approved reopening')


def qa_records(items):
    result = {}
    for row in items:
        key = row['id']
        if not re.fullmatch(r'QA-[0-9]+', key) or key in result or row['revision'] < 1:
            raise ValueError(f'Invalid QA record {key}')
        result[key] = row
    return result


def validate_qa(base, current, approvals=()):
    for key, old in qa_records(base).items():
        updated = current.get(key)
        if updated is None:
            raise ValueError(f'Missing QA package {key}')
        if updated != old and updated['revision'] != old['revision'] + 1:
            raise ValueError(f'Stale QA revision for {key}')
        if old['status'] == 'Complete' and updated['status'] != old['status']:
            if not approved_transition(old, updated, approvals):
                raise ValueError(f'QA package {key} needs an owner-approved reopening')


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--write', action='store_true')
    parser.add_argument('--base', help='validated Git revision to compare')
    args = parser.parse_args()
    store = json.loads((ROOT / STORE).read_text())
    tasks = records(store['tasks'])
    if args.base:
        data = subprocess.check_output(['git', 'show', f'{args.base}:{STORE}'], cwd=ROOT)
        prior = json.loads(data)
        validate(prior['tasks'], tasks, prior.get('approved_transitions', []))
        validate_qa(prior.get('qa_packages', []), qa_records(store['qa_packages']), prior.get('approved_transitions', []))
    packages = qa_records(store['qa_packages'])
    rows = []
    milestones = []
    for r in tasks.values():
        version = r['release']
        if r['shipped_tag']:
            subprocess.run(['git', 'rev-parse', '--verify', '--quiet', 'refs/tags/' + r['shipped_tag']],
                           cwd=ROOT, stdout=subprocess.DEVNULL, check=True)
        if r['shipped_tag'] and r['commit']:
            subprocess.run(['git', 'merge-base', '--is-ancestor', r['commit'], r['shipped_tag']], cwd=ROOT, check=True)
        values = [r[k] for k in ('id', 'title', 'status', 'progress', 'release', 'owner', 'dependencies', 'notes')]
        rows.append('| ' + ' | '.join(str(v) for v in values) + ' |')
        milestones.append(dict(id=r['id'], title=r['title'], status=r['status'], progress=r['progress'],
                               version=None if version == '—' else version, detail=r['dashboard_detail'] or r['notes']))
    board = ROOT / 'agent-docs/BOARD.md'
    text = board.read_text()
    start = text.index('\n| 1 |', text.index('\n## Roadmap / tasks')) + 1
    end = text.index('\n\n', start)
    text = text[:start] + '\n'.join(rows) + text[end:]
    header = '| Package (public-safe label) | Owner | Status | Notes |\n'
    start = text.index('\n', text.index(header) + len(header)) + 1
    end = text.index('\n\n', start)
    queue = ['| ' + ' | '.join(r[k] for k in ('label', 'owner', 'status', 'notes')) + ' |'
             for r in packages.values()]
    dashboard = dict(backlog=[], milestones=milestones, project='Breath of Fire Recomp', updatedAt=store['updatedAt'])
    outputs = {board: text[:start] + '\n'.join(queue) + text[end:],
               ROOT / 'docs/dashboard/milestones.json': json.dumps(dashboard, indent=2, ensure_ascii=False) + '\n'}
    for path, expected in outputs.items():
        if args.write:
            path.write_text(expected)
        elif path.read_text() != expected:
            raise SystemExit(f'{path.name} is stale. Run scripts/task-records.py --write.')


if __name__ == '__main__':
    main()
