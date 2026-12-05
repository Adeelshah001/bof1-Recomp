"""Permanent negative controls for task revision, completion and patch order."""
import runpy
from pathlib import Path

here = Path(__file__).parent
tracker = runpy.run_path(str(here / 'task-records.py'))
guard = runpy.run_path(str(here / 'check-recovery.py'))
old = dict(id='1', status='complete', progress=100, revision=7)


def rejected(check, *args):
    try:
        check(*args)
    except ValueError:
        return
    raise AssertionError(f'{check.__name__} accepted invalid input {args}')


validate = tracker['validate']
rejected(validate, [old], {})
rejected(validate, [old], {'1': dict(old, notes='stale content')})
rejected(validate, [old], {'1': dict(old, status='active', revision=8)})
validate([old], {'1': dict(old, notes='new evidence', revision=8)})
order = guard['validate_order']
rejected(order, ['A'], ['A', 'B'], ['A', 'B'])
rejected(order, ['B', 'A'], ['A', 'B'], ['A', 'B'])
rejected(order, ['A'], ['A'], ['A', 'B'])
order(['A', 'C', 'B'], ['A', 'B', 'C'], ['A', 'B'])
print('Tracker and patch negative controls passed')
