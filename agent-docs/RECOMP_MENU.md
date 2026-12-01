# Recomp Menu

The first pass uses GBARecomp's SDL runtime overlay with recomp-ui
`48defe1761cce477096e74300f7647e4fed6f623`. It is an opt-in development build
on main, separate from v0.1. The existing input bindings and battery saves remain the
basis of the game.

After preparing the ROM and BIOS with the normal build, configure the
existing CMake build directory with
`-DGBARECOMP_RUNTIME_UI_ROOT=<path-to-recomp-ui>`, then build `BOF1R`.
Linux needs OpenGL and X11 development headers for this prototype in
addition to its usual setup dependencies.

F1 opens and closes the overlay. The host pauses guest execution while the
menu is open and keeps rendering the current frame. The existing controller
Start+Back chord also opens the overlay. Save-state shortcuts remain disabled.

Generated-code fixtures linked the Linux and Windows x64 menu builds.
A Linux SDL window fixture opened and closed the overlay with F1 and
rendered a 960×640 frame. The prototype still needs validation during
gameplay with the user's inputs.
