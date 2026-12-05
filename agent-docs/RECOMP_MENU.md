# Recomp Menu

Milestone #5 is separate from the original GBA menus and the launcher.

- **L2** or **F1** opens/closes the overlay; **B** or **Esc** closes it.
- **D-pad up/down** or **up/down arrows** select a row; **A** or **Enter**
  acts on it. On the Widescreen row, Left selects Off and Right selects On.
- **Fast forward** cycles Off (1×), 2×, and 4× with **A**, **Enter**, or **Right**.
  **Left** cycles backward. The selection lasts for the current session.
  Holding **R2** uses the faster of the configured hold speed and the selected
  speed. Releasing **R2** returns to the selected speed. Widescreen is saved to
  the existing Video setting.
- The guest pauses while the overlay is open. The two settings do not expose
  save states or affect the game's original menu data.
- **Controls** (always the last row) opens the controller remapping page:
  pick a GBA button, press **A**, then press the controller button, trigger
  or stick direction to bind it. Bindings save to `keybinds.ini` section
  `[pad1]` next to the exe (same encoding as the Assist pads) and survive
  relaunch; **Reset defaults** restores the stock mapping. **B**/**Esc**
  goes back; while a capture is waiting, **Esc** cancels it and **L2**/**F1**
  still close the menu, so the left trigger cannot be captured. Menu
  navigation always uses the stock buttons, not the remapped ones, and the
  host's own L2/R2 actions keep priority over guest bindings on the
  triggers. The left stick also drives the D-pad in game until a
  direction is remapped; Switch buttons use the same positional layout
  as Xbox and PlayStation pads; if a virtual controller grabs the slot
  first, plugging the real one in takes over; and holding Space to
  close the menu no longer triggers fast-forward. Keyboard bindings are
  unchanged (the `[player1]` section).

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
