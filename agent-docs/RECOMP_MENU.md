# Recomp Menu

Milestone #5 is separate from the original GBA menus and the launcher.

- **L2** or **F1** opens/closes the overlay; **B** or **Esc** closes it.
- **D-pad up/down** or **arrow keys** select a row; **A** or **Enter** changes it.
- **R2** is hold-to-fast-forward. The menu's Fast forward setting separately
  latches it for this session. Widescreen is saved to the existing Video setting.
- The guest pauses while the overlay is open. The two settings do not expose
  save states or affect the game's original menu data.

The desktop host decodes the original frame, cursor, and font directly from
the already validated, Improved-patched USA ROM and composites the complete
overlay at alpha 128. No game assets are packaged separately. The menu plays
the original two cue sequences using their original ROM instrument; the host
renders them to its mono output without stepping the paused guest.
The old optional recomp-ui proof of concept is not needed for this menu.

Development checks: Linux SDL real-ROM run; virtual-controller press, hold and
release from the running title; pixel-identical paused frames; widescreen
setting writes to config.ini; local decoder check that both cue buffers are
valid and distinct. A real-ROM stock-menu A/B capture matched the host cues'
leading 832 Hz pitch and their audible duration (within 35 ms); gain was
calibrated to the stock menu. This is not a sample-exact mixer replacement.
Windows sources passed a MinGW syntax check. Real Windows with a physical
controller and audio output is still to be tested.
