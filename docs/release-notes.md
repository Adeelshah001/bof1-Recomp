## Changes since v0.4.2

- **Windows setup:** Fixed installs in paths with spaces and a rebuild loop caused by future-dated files in the ZIP. The ROM picker stays with the setup window, and Cancel exits without starting a build.
- **Install and Retry:** Reuse verified ROM and BIOS build output, refresh tools in place, and keep existing settings, saves, and previous game binaries.
- **Omni updater:** Added safe activation on filesystems without hard links, stopped automatic retries of a known failed package, and kept manual retry available. Fixed Linux update dialogs and added Windows update progress messages.
- **macOS and languages:** Fixed launching via a shortcut, improved Command Line Tools guidance, and fixed macOS language-switch restarts. Restored the Recomp Menu for European and Japanese profiles and corrected English ROM selection on Linux and macOS.
- **Gameplay:** Fixed right-edge black bars in Drogen North and Camlon and resolved cold-cache misses along newly verified menu and field routes.

Windows, Linux, and macOS downloads still require only a supported game ROM. Native gameplay and full hardware QA are separate from the package checks.
