"""Require prior, change-specific review for regression deletions and suspected reversals."""
import argparse
import hashlib
import json
import subprocess
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
STORE = 'agent-docs/tasks.json'


def git(*args):
    return subprocess.check_output(['git', *args], cwd=ROOT)


def code_lines(diff, sign):
    lines = diff.decode(errors='replace').splitlines()
    return {line[1:].strip() for line in lines if line.startswith(sign) and
            not line.startswith(sign * 3) and len(line[1:].strip()) > 5}


def signal(path, diff, prior):
    removed = code_lines(diff, '-')
    if not removed:
        return None
    if path.startswith(('tests/', '.github/workflows/', 'scripts/check-', 'scripts/review-recovery-')) or path.endswith('_test.cpp'):
        return 'review changed regression constraints'
    if path.startswith(('patches/', 'scripts/', 'src/')) or path in ('CMakeLists.txt', 'BOF1R.cpp', 'start_bof1r_recomp.ps1'):
        restored = code_lines(diff, '+')
        for historical in prior():
            if removed & code_lines(historical, '+') and restored & code_lines(historical, '-'):
                return 'review possible reversal of a prior change'
    return None


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('base')
    args = parser.parse_args()
    # Bootstrap once. Future exceptions must already exist on the reviewed base.
    if not git('ls-tree', '--name-only', args.base, 'scripts/review-recovery-diff.py').strip():
        return
    store = json.loads(git('show', f'{args.base}:{STORE}'))
    approvals = {a['sha256'] for a in store.get('reviewed_diffs', [])
                 if a.get('reason') and a.get('review')}
    flags = ['--no-color', '--no-ext-diff', '--no-renames', '--unified=0']
    for path in git('diff', '--name-only', '--no-renames', '-z', args.base, 'HEAD').decode().split('\0')[:-1]:
        diff = git('diff', *flags, args.base, 'HEAD', '--', path)
        def historical():
            history = git('log', '-n', '20', '--format=%H', args.base, '--', path)
            for commit in history.decode().splitlines():
                yield git('show', *flags, '--format=', commit, '--', path)
        reason = signal(path, diff, historical)
        if reason:
            digest = hashlib.sha256(diff).hexdigest()
            if digest not in approvals:
                raise ValueError(f'{path}: {reason}. Submit the rationale and exact diff {digest} for independent prior review.')


if __name__ == '__main__':
    main()
