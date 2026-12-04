## Changes since v0.4.3

- Added controller remapping: open the Recomp Menu, choose Controls, and rebind any game button; the layout is saved between launches and can be reset to defaults.
- Fixed a first-launch failure that stopped recompilation at 30% after the compiler had already produced valid output. The Retry cache now accepts the compiler’s expected ROM and BIOS symbol maps while still rejecting incomplete output and stray files.
- Added a native Windows regression check using the bundled compiler with synthetic instructions and the open BIOS, covering both a fresh build and a retry.
