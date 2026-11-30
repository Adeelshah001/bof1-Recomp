# Music mixer — native hook design (found 2026-11-30)

## The problem
The game's music mixer (inside the sound driver copied to memory at
0x03005200-0x03005700, mixer entry 0x030054B0) is not compiled code in the
recomp, so every music tick runs it on the slow interpreter path
(~51.8M interpreted instructions in the last coverage log). It also rewrites
parts of its own code while running, so it can never be baked in or healed
from a snapshot.

## What I verified
- The engine already contains a ready-made native replacement for exactly
  this mixer (src/gba/mp2k_native.cpp, "mp2k_native_mix") — but nothing in
  the engine calls it. It was left as a part to be fitted per game.
- The engine's detector finds Breath of Fire's sound driver in the patched
  ROM: driver entry 0x03005201, and the layout check it gates on (PCM ring
  at +0x350) passes. So this game's driver is the same family the native
  mixer was built and reviewed for (Mario Kart Super Circuit's driver).
- The engine also has a "shadow" mixer that re-renders the music in higher
  quality. It does NOT save CPU (the game's own mixer still runs), so it is
  not the fix by itself.

## Qualification — DONE 2026-11-30 (live capture via a local emulator run)
- SoundInfo found live at 0x0203EB40 with the expected 'Smsh' ID.
- Channels at +0x50 carry live music data in the standard layout.
- Both PCM rings sit exactly where the native mixer expects them:
  +0x350 (fed to sound output A) and +0x980 (output B), both full of
  freshly mixed audio while the title music plays.
So the layout matches. What remains is the adapter + the A/B audio match.

## The job (next round)
2. Build the missing adapter: when the game calls the mixer, run the native
   mixer instead and skip the slow path, keeping the call's inputs/outputs
   identical.
3. A/B test: record the same song both ways (slow path vs native) and
   compare the audio samples; they must match before this ships in the
   one main build. Fall back to the slow path automatically on any input
   the native mixer says it doesn't support (it already validates inputs
   and refuses cleanly).

## Risk notes
- Getting the call adapter wrong = silence or crashes, so this ships only
  after the A/B audio match, never on hope.
- The rest of the sound driver (the part that advances the song) still runs
  as compiled game code — only the mix itself is replaced, which is where
  the slow-path cost is.
