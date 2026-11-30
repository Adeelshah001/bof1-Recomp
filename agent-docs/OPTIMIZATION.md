# Optimization pass — 2026-11-30

Went over the game project (build files, settings, launcher) and the
framework hot spots found during the bug investigations.

## Applied
- **Game code now builds for speed, not size** (CMakeLists.txt):
  the recompiled game library — most of what the exe runs — was built
  with /O1 (smallest size). Changed to /O2 (fastest speed), the normal
  Release setting. Expect a general speed-up everywhere; the trade-off
  is a somewhat bigger exe and a longer compile.

## Already good (checked, no change)
- Build type is Release; the framework runtime library already builds
  at full speed settings.
- Healed-code cache is saved between runs (second launch onwards skips
  re-healing), diagnostic replay is off, save flushing is debounced.

## Flagged, NOT applied (Adeel's call)
- **Heal compiler**: code the game heals at runtime is compiled by TCC
  with no optimization. Swapping the build to download a MinGW gcc
  instead would make healed code much faster (-O2). Bigger build change;
  TCC was chosen on purpose for reliability. Say the word and it goes in.
- **Fast-forward speed** is set to 2x (launcher default). 4x is a
  one-line settings change if wanted.

## The ceiling
The music mixer still runs through the slow interpreter — it is the
single biggest remaining cost, and its fix is the native audio hook,
which is parked until the current build is test-confirmed (one change
at a time). No other per-frame waste was found: the save/new-area hitch
was already fixed by throttling the report-file writes.
