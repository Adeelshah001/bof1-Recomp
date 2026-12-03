#!/usr/bin/env bash
set -euo pipefail
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
root=$PWD
local_build="$root/LocalBuild"
framework="$root/preparation/gbarecomp"
generated="$local_build/BOF1R_Recomp"
stage="$local_build/bootstrap-staging"
patch='Breath of Fire Improved 2.2.ips'
patch_archive='Breath of Fire Improved (GBA) - RHDN 3214.7z'
gui=false
if [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]] && command -v zenity >/dev/null; then gui=true; fi
title='Breath of Fire Recomp'

message() {
    if "$gui"; then zenity --error --title="$title" --text="$1" || true; else printf '%s\n' "$1" >&2; fi
}

for tool in python3 cmake ninja c++ flock; do
    if ! command -v "$tool" >/dev/null; then
        message "Missing $tool. See README.txt for the Linux package requirements."
        exit 1
    fi
done
mkdir -p "$stage"
exec 9>"$local_build/setup.lock"
if ! flock -n 9; then message 'Setup is already running.'; exit 1; fi
if [[ ! -f "$framework/CMakeLists.txt" ]]; then message 'Extract the complete release ZIP before starting setup.'; exit 1; fi

pick() {
    local prompt=$1 target=$2 selected ext
    if "$gui"; then
        if [[ "$target" == 'Breath of Fire (USA).zip' && -d "$game_dir" && ! -L "$game_dir" ]]; then
            selected=$(zenity --file-selection --title="$prompt" --filename="$game_dir/") || exit 0
        else
            selected=$(zenity --file-selection --title="$prompt") || exit 0
        fi
    elif [[ -t 0 ]]; then
        read -er -p "$prompt: " selected
        selected=${selected/#\~\//"$HOME"/}
    else
        message "Missing $target. Open BOF1R.exe from a terminal or install Zenity."
        exit 1
    fi
    ext=${selected##*.}
    case "$target:${ext,,}" in
        'Breath of Fire (USA).zip:gba') target='Breath of Fire (USA).gba' ;;
        "$patch_archive:ips") target=$patch ;;
        'Breath of Fire (USA).zip:zip'|"$patch_archive:7z"|gba_bios.bin:bin) ;;
        *) message "Unsupported file selected for $target."; exit 1 ;;
    esac
    if [[ -f "$root/preparation/private-rom-only" && "$target" == Breath\ of\ Fire\ \(USA\).* ]]; then
        [[ -f "$selected" ]] || { message 'Could not open the selected ROM.'; exit 1; }
        rom_args=("$selected")
        return
    fi
    if [[ ! -f "$selected" ]] || ! cp --no-clobber -- "$selected" "$target"; then
        message "Could not import $target."
        exit 1
    fi
}

game_dir="$root/game"
if [[ ! -e "$game_dir" && ! -L "$game_dir" ]]; then mkdir -- "$game_dir"; fi
rom_args=()
if [[ ! -f 'Breath of Fire (USA).gba' && ! -f 'Breath of Fire (USA).zip' ]]; then
    candidates=()
    if [[ -d "$game_dir" && ! -L "$game_dir" ]]; then
        for candidate in "$game_dir"/*; do
            [[ -f "$candidate" && ! -L "$candidate" ]] || continue
            ext=${candidate##*.}
            case ${ext,,} in gba|zip) candidates+=("$candidate");; esac
        done
    fi
    if (( ${#candidates[@]} == 1 )); then
        rom_args=("${candidates[0]}")
    else
        pick 'Select your clean USA ROM (.gba or .zip)' 'Breath of Fire (USA).zip'
    fi
fi
private=false
local_patch="$root/$patch"
bios_name=gba_bios.bin
bios_config="$framework/bios/gba_bios.toml"
zip_tool=
if [[ -f "$root/preparation/private-rom-only" ]]; then
    private=true
    local_patch="$root/preparation/$patch"
    bios_name=open-gba-bios.bin
    bios_config="$root/preparation/open_bios.reference.toml"
    if [[ ! -f "$local_patch" || ! -f "$root/preparation/$bios_name" || ! -f "$bios_config" ]]; then
        message 'Incomplete private ROM-only package. Extract the entire ZIP again.'
        exit 1
    fi
    generated="$local_build/BOF1R_ROMOnly"
    build_dir="$local_build/build-rom-only"
else
    build_dir="$local_build/build"
    [[ -f "$patch" || -f "$patch_archive" ]] || pick 'Select the Improved patch (.ips or .7z)' "$patch_archive"
    [[ -f gba_bios.bin ]] || pick 'Select your GBA BIOS (.bin)' gba_bios.bin
    if [[ ! -f "$local_patch" ]]; then
        if command -v 7zz >/dev/null; then zip_tool=7zz; elif command -v 7z >/dev/null; then zip_tool=7z
        else message 'Install 7-Zip or provide the extracted IPS patch.'; exit 1; fi
    fi
fi
game_exe="$root/BOF1R.exe"
if "$private"; then game_exe="$root/BOF1R-game"; fi

# A CMake cache remembers absolute paths from the run that created
# it. If this install folder moved, the cache points at the old
# location: drop the build folder and configure clean (the Windows
# setup does the same; for the private layout a foreign cache means
# a mixed-up folder, so stop instead).
for cache_dir in "$local_build/recompiler" "$build_dir"; do
    if [[ -f "$cache_dir/CMakeCache.txt" ]] && ! grep -qF "$root" "$cache_dir/CMakeCache.txt"; then
        if [[ "$cache_dir" == "$build_dir" && "$private" == true ]]; then
            message 'Private build cache belongs to another install. Use a new folder.'
            exit 1
        fi
        rm -rf "$cache_dir"
    fi
done

build() (
    set -e
    exec 3>&1 >"$local_build/setup.log" 2>&1
    printf '8\n#Verifying game files\n' >&3
    if [[ ! -f "$local_patch" ]]; then
        local_patch="$stage/$patch"
        "$zip_tool" x -so "$patch_archive" "$patch" >"$local_patch"
    fi
    python3 scripts/prepare-assets.py "$root" "$root/game-data" "$local_patch" "${rom_args[@]}"
    printf '20\n#Building the recompiler\n' >&3
    cmake -S "$framework" -B "$local_build/recompiler" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DGBARECOMP_TOMLPP_INCLUDE_DIR="$root/preparation/tomlplusplus"
    cmake --build "$local_build/recompiler" --target gba_recompile --parallel "$(nproc)"
    recompiler="$local_build/recompiler/gba_recompile"
    printf '40\n#Recompiling the ROM and BIOS\n' >&3
    "$recompiler" --rom "$root/game-data/bof1_improved_usa.gba" --config "$root/game.toml" --out "$generated/generated"
    "$recompiler" --bios "$root/game-data/$bios_name" --config "$bios_config" --out "$generated/bios"
    printf '65\n#Building the game\n' >&3
    cmake -S "$root" -B "$build_dir" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DGBARECOMP_ROOT="$framework" -DBOF1R_RECOMP_OUTPUT="$generated" \
        -DGBARECOMP_GENERATED_BIOS_DIR="$generated/bios" -DCMAKE_RUNTIME_OUTPUT_DIRECTORY="$stage"
    cmake --build "$build_dir" --target BOF1R --parallel "$(nproc)"
    test -x "$stage/BOF1R.exe"
    # Always replace: --no-clobber silently kept the stale binary on
    # rebuilds (and its exit status differs between coreutils
    # versions, which under set -e could also fail the build).
    mv -f -- "$stage/BOF1R.exe" "$game_exe"
    printf '100\n#Setup complete\n' >&3
)

set +e
if "$gui"; then
    # Drain progress if the dialog is closed while the compiler is still running.
    build | {
        zenity --progress --title="$title" --text='Preparing setup...' --percentage=0 --auto-close --no-cancel || true
        cat >/dev/null
    }
else
    build | sed -n 's/^#//p'
fi
result=$?
if (( result != 0 )); then message 'Setup failed. See LocalBuild/setup.log and try again.'; exit "$result"; fi
exec 9>&-
exec "$game_exe" "$@"
