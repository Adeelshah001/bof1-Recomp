"""Validate exclusive branch claims, including the files changed inside overlays."""
import argparse
import json
import re
import subprocess
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
REGISTRY = 'agent-docs/leases.json'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def patch_paths(data):
    stats = subprocess.check_output(['git', 'apply', '--numstat', '-z', '-'], input=data, cwd=ROOT)
    return {'upstream/' + row.split('\t', 2)[2] for row in stats.decode().split('\0') if row}


def claims(registry):
    if not registry['integrator'] or registry['integrator'] != registry['tracker_writer']:
        raise ValueError('The tracker requires the designated integration writer')
    owners = {}
    lanes = {}
    for lane in registry['active']:
        branch = lane['branch']
        if branch in lanes or not branch or not lane['owner'] or not re.fullmatch('[a-f0-9]{40}', lane['base']):
            raise ValueError('Invalid branch, owner or base in claim')
        paths = set(lane['paths'])
        if not paths or len(paths) != len(lane['paths']):
            raise ValueError(f'Empty or duplicate paths in {branch}')
        for path in paths:
            if str(PurePosixPath(path)) != path or path.startswith('/') or '..' in PurePosixPath(path).parts:
                raise ValueError(f'Invalid lease path {path}')
            if path in owners:
                raise ValueError(f'{path} already leased by {owners[path]}')
            owners[path] = branch
        lanes[branch] = paths
    return lanes


def targets(base, changed):
    result = set(changed)
    for name in changed:
        if name.startswith('patches/') and name.endswith('.patch'):
            if name in git('ls-tree', '--name-only', base, '--', name).decode().splitlines():
                result.update(patch_paths(git('show', f'{base}:{name}')))
            if (ROOT / name).exists():
                result.update(patch_paths((ROOT / name).read_bytes()))
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base')
    parser.add_argument('--branch')
    args = parser.parse_args()
    registry = json.loads((ROOT / REGISTRY).read_text())
    claims(registry)
    for lane in registry['active']:
        subprocess.run(['git', 'merge-base', '--is-ancestor', lane['base'], args.base], cwd=ROOT, check=True)
        for name in lane['paths']:
            if name.startswith('patches/') and name.endswith('.patch') and (ROOT / name).exists():
                missing = patch_paths((ROOT / name).read_bytes()) - set(lane['paths'])
                if missing:
                    raise ValueError(f'{name} needs underlying leases {sorted(missing)}')
    if not args.branch or not git('ls-tree', '--name-only', args.base, REGISTRY).strip():
        return
    changed = git('diff', '--name-only', '--no-renames', '-z', args.base, 'HEAD').decode().split('\0')[:-1]
    required = targets(args.base, changed) - {REGISTRY}
    prior = claims(json.loads(git('show', f'{args.base}:{REGISTRY}')))
    missing = required - prior.get(args.branch, set())
    if missing:
        raise ValueError(f'{args.branch} needs a prior exclusive assignment for {sorted(missing)}')


if __name__ == '__main__':
    main()
