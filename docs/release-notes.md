## Changes since v0.4.4

- Faster first-time compilation with the bundled tools on Windows, Linux and macOS. In one clean USA-ROM Windows test, compilation fell from 13m 02s to 5m 26s, and the game window opened in 6m 10s. Timing varies by machine.
- Windows now shows elapsed compile time and lets you cancel a long build.
- Recomp Menu → Controls lets you remap gamepad buttons, keep your bindings across launches, and restore defaults. A failed save no longer damages existing bindings.
- Improved updater retries and platform selection. Preview builds no longer offer to install a stable release over themselves.
- More of the Japanese early-game route compiles ahead of time, reducing interpreter fallback.

Packages passed Windows, Linux and macOS CI. Physical Mac and controller playtesting is still pending.
