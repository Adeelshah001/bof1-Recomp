"""Validate the merge candidate against its base and inventory all framework patches."""
import argparse
import json
import os
import re
import runpy
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
tracker = runpy.run_path(str(ROOT / 'scripts/task-records.py'))


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT, text=True)


def validate_order(order, paths, previous):
    if len(order) != len(set(order)) or set(order) != set(paths):
        raise ValueError('Missing, duplicate, or unregistered framework patch')
    if [patch for patch in order if patch in previous] != previous:
        raise ValueError('Previously registered patches were removed or reordered')


def verify_merge_base(current, parents):
    if len(parents) != 2 or current != parents[0]:
        raise ValueError('The tested merge result must include the current target tip as its first parent')


def historical_payload(row):
    return {k: v for k, v in row.items() if k != 'revision'}


def reject_reintroduced(old, new, earlier, approvals):
    if new == old or tracker['approved_transition'](old, new, approvals):
        return
    if historical_payload(new) == historical_payload(earlier) and historical_payload(old) != historical_payload(new):
        raise ValueError(f"Stale content reintroduced for {new['id']}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base')
    args = parser.parse_args()
    target = os.environ.get('GITHUB_BASE_REF')
    if target and os.environ.get('GITHUB_EVENT_NAME') == 'pull_request':
        remote = git('ls-remote', '--exit-code', 'origin', 'refs/heads/' + target).split()[0]
        verify_merge_base(remote, git('show', '-s', '--format=%P', 'HEAD').split())
    tracked = set(git('ls-tree', '-r', '--name-only', args.base).splitlines())
    path = 'patches/order.txt'
    order = (ROOT / path).read_text().splitlines()
    if path in tracked:
        previous = git('show', f'{args.base}:{path}').splitlines()
    else:
        launcher = git('show', f'{args.base}:start_bof1r_recomp.ps1')
        previous = re.findall(r"'(gbarecomp-[^']+\.patch)'", launcher)
    validate_order(order, [p.name for p in (ROOT / 'patches').glob('*.patch')], previous)
    memory = 'agent-docs/PROJECT_MEMORY.md'
    if not (ROOT / memory).read_bytes().startswith(subprocess.check_output(
            ['git', 'show', f'{args.base}:{memory}'], cwd=ROOT)):
        raise ValueError('Project memory must retain its historical entries')
    store = tracker['STORE']
    tasks = tracker['records'](json.loads((ROOT / store).read_text())['tasks'])
    if store in tracked:
        prior = json.loads(git('show', f'{args.base}:{store}'))
        approvals = prior.get('approved_transitions', [])
        tracker['validate'](prior['tasks'], tasks, approvals)
        current = json.loads((ROOT / store).read_text())['qa_packages']
        tracker['validate_qa'](prior.get('qa_packages', []), tracker['qa_records'](current), approvals)
        for section, records in [('tasks', tasks), ('qa_packages', tracker['qa_records'](current))]:
            changed = {row['id']: row for row in prior.get(section, []) if records[row['id']] != row}
            if not changed:
                continue
            for revision in git('log', '--format=%H', args.base, '--', store).splitlines():
                earlier = json.loads(git('show', f'{revision}:{store}'))
                for row in earlier.get(section, []):
                    if row['id'] in changed:
                        reject_reintroduced(changed[row['id']], records[row['id']], row, approvals)
    else:
        old_ids = set(re.findall(r'^\| (\d[\d.]*) \|', git('show', f'{args.base}:agent-docs/BOARD.md'), re.M))
        if old_ids - tasks.keys():
            raise ValueError('Migration lost historical tasks')
    for path in tracked:
        if (path.startswith(('tests/fixtures/', 'scripts/check-')) or path.endswith('_test.cpp')) and not (ROOT / path).is_file():
            raise ValueError(f'Missing regression test: {path}')


if __name__ == '__main__':
    main()
