# Recomp Menu

Milestone #5 is separate from the original GBA menus and the launcher.

- **L2** or **F1** opens/closes the overlay; **B** or **Esc** closes it.
- **D-pad up/down** or **up/down arrows** select a row; **A** or **Enter**
  toggles it. Left/right explicitly pick Off/On.
- **R2** is hold-to-fast-forward. The menu's Fast forward setting separately
  latches it for this session. Widescreen is saved to the existing Video setting.
- The guest pauses while the overlay is open. The two settings do not expose
  save states or affect the game's original menu data.
- **Controls** follows the last device you deliberately used. Use **Left/Right**
  to choose binding slot 1 or 2, then **Enter** or controller **A** and the
  new key, button, or stick direction. Either slot can drive the guest action.
  **Delete** or the controller's top face button (**Y** in the menu's
  positional labels) clears only the selected slot.
- **Share binding** asks before assigning one physical input to two different
  GBA actions. It names the affected actions and starts on **No**. **Yes**
  keeps the existing assignment too; a small **+** marks a shared binding.
  **Esc** or the menu trigger can cancel without changing the binding.
- **Reset defaults** resets both slots only for the current device. Existing
  **keybinds.ini** entries in **[player1]** and **[pad1]** still load as slot 1;
  slot 2 uses the corresponding **_alt** entry. The stock D-pad bindings keep
  their inherited left-stick alternatives. Editing or clearing one slot
  leaves the other alone. Menu navigation stays on the stock controls. Small stick drift,
  releases, and updates from a held axis do not switch devices. **F10** and
  the host menu and Assist triggers keep their host roles.

The desktop host decodes the original frame, cursor, and font directly from
the already validated, Improved-patched USA ROM. Stock Options and file
select both blend only their panel (GBA coefficients 15/16 panel and 6/16
underlying scene); the cursor and labels are opaque except for transparent
palette entries. The host matches that split with portable SDL layers.
No game assets are packaged separately. The menu plays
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

Opacity check: the local blend fixture measured at most 1 RGB unit versus
the expected 8-bit mix on both the SDL software and OpenGL renderers.
It also checked transparent pixels and exact foreground colors.

Quality pass: final Linux visual capture from gameplay, not a generated
mockup. The font test covers both halves of W across the tile row boundary.
Real-game telemetry verifies no guest advancement with the overlay open,
L2 rearm after focus changes, normal speed after R2 release, both toggle
directions, keyboard and controller input, and the original cue sequences
on SDL callback and direct-queue audio paths. The menu redraws after resize
and SDL render-target reset. The Windows game executable also cross-links;
this does not substitute for launching it on real Windows hardware.
