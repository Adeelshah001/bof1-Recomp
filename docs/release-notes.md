## Changes since v0.4.7

- **Windows updater hotfix:** Fixed a Windows PowerShell 5.1 launcher error that could start the previous game after a new update had already downloaded, verified, and built. The launcher now opens the verified game and keeps the existing save path. Retrying a completed update reuses its compiled files.
- No gameplay changes. The Linux and macOS builds are included for version consistency.

### If v0.4.7 still opens after updating on Windows

The old launcher cannot fix itself by retrying. If your **installed launcher is v0.4.7**, close the game and launcher, download and extract the v0.4.8 Windows ZIP, and keep the existing installation. In the folder beside your usual `BOF1R.exe`, rename the old `start_bof1r_recomp.ps1` to `start_bof1r_recomp.ps1.bak`, then copy in only the same-named script from the new ZIP. Reopen your usual `BOF1R.exe` and select your existing profile. Do not run the script directly or move your saves. Keep the original script as a backup. Do not use this file replacement on a different launcher version or a modified installation.
