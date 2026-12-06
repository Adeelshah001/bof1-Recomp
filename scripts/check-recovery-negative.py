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

lease = runpy.run_path(str(here / 'check-leases.py'))
original = dict(branch='lane/a', owner='Astra', base='a' * 40,
                paths=['patches/one.patch', 'upstream/src/runtime/runtime.cpp'])
competing = dict(original, branch='lane/b', paths=['patches/two.patch', 'upstream/src/runtime/runtime.cpp'])
registry = dict(integrator='Astra', tracker_writer='Astra', active=[original, competing])
rejected(lease['claims'], registry)
lease['claims'](dict(registry, active=[competing]))
sample = b'diff --git a/src/runtime/runtime.cpp b/src/runtime/runtime.cpp\n--- a/src/runtime/runtime.cpp\n+++ b/src/runtime/runtime.cpp\n@@ -1 +1 @@\n-old\n+new\n'
assert lease['patch_paths'](sample) == {'upstream/src/runtime/runtime.cpp'}

qa = dict(id='QA-001', status='Complete', revision=3)
rejected(tracker['validate_qa'], [qa], {})
rejected(tracker['validate_qa'], [qa], {'QA-001': dict(qa, revision=4, status='Available')})
rejected(tracker['validate_qa'], [qa], {'QA-001': dict(qa, owner='stale')})

client = runpy.run_path(str(here.parent / 'agent-docs/tools/tcp_drive.py'))['Client']
class Capture:
    def call(self, **payload):
        return payload
assert client.run(Capture(), 18, 'DOWN') == dict(cmd='run_frames', n=18, keyinput=895)
print('Lease, QA records and gamepad protocol controls passed')

signals = runpy.run_path(str(here / 'review-recovery-diff.py'))
change = b'@@ -1 +1 @@\n-assert(correct_result);\n+return true;\n'
assert signals['signal']('tests/fixtures/probe.cpp', change, lambda: ()) is not None
reversed_change = b'@@ -1 +1 @@\n-return true;\n+assert(correct_result);\n'
assert signals['signal']('src/main.cpp', change, lambda: [reversed_change]) is not None
assert signals['signal']('src/main.cpp', change, lambda: []) is None

guard['verify_merge_base']('current', ['current', 'topic'])
rejected(guard['verify_merge_base'], 'current', ['outdated', 'topic'])
rejected(guard['verify_merge_base'], 'current', ['topic'])
rejected(guard['reject_reintroduced'], dict(old, notes='currently verified'), dict(old, notes='old claim', revision=8),
         dict(old, notes='old claim', revision=5), [])
