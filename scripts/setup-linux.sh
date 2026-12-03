#!/usr/bin/env bash
set -eo pipefail
caller=$PWD
cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.."
root=$PWD
input_root=${BOF1R_OMNI_INPUT_ROOT:-$root}
local_build="$root/LocalBuild"
framework="$root/preparation/gbarecomp"
patch='Breath of Fire Improved 2.2.ips'
patch_archive='Breath of Fire Improved (GBA) - RHDN 3214.7z'
gui=tty
if [[ "$(uname -s)" == Darwin ]] && command -v osascript >/dev/null; then gui=mac
elif [[ -n "${DISPLAY:-}${WAYLAND_DISPLAY:-}" ]] && command -v zenity >/dev/null; then gui=zenity; fi
[[ "${BOF1R_OMNI_HEADLESS:-}" != 1 && "${BOF1R_OMNI_BUILD_ONLY:-}" != 1 ]] || gui=tty
if [[ "$(uname -s)" == Darwin ]]; then
    export PATH="/opt/homebrew/bin:/usr/local/bin:$PATH"
    if command -v brew >/dev/null; then
        sdl=$(brew --prefix sdl2 2>/dev/null || true)
        if [[ -d "$sdl" ]]; then export CMAKE_PREFIX_PATH="$sdl${CMAKE_PREFIX_PATH:+:$CMAKE_PREFIX_PATH}"; fi
    fi
fi
title='Breath of Fire Recomp'

message() {
    case "$gui" in
        zenity) zenity --error --title="$title" --text="$1" || true ;;
        mac) osascript -e 'on run argv' -e 'display alert "Breath of Fire Recomp" message (item 1 of argv)' -e 'end run' "$1" || true ;;
        *) printf '%s\n' "$1" >&2 ;;
    esac
}

pick() {
    case "$gui" in
        zenity) zenity --file-selection --title="$1" ;;
        mac) osascript -e 'on run argv' -e 'return POSIX path of (choose file with prompt (item 1 of argv))' -e 'end run' "$1" ;;
        *)
            if [[ ! -t 0 ]]; then message "$1. Launch from a terminal or install Zenity."; return 1; fi
            local selected
            read -er -p "$1: " selected
            printf '%s\n' "${selected/#\~\//"$HOME"/}"
            ;;
    esac
}

region=
rom=
language=
check_update=false
args=()
while (( $# )); do
    case "$1" in
        -h|--help) printf '%s\n' 'BOF1R Omni [--region usa|eu|jp] [--rom PATH] [--language en|fr|de|ja] [--check-update]'; exit 0 ;;
        --check-update) check_update=true; shift ;;
        --region|--rom|--language)
            (( $# >= 2 )) || { message "Missing value for $1."; exit 2; }
            case "$1" in --region) region=$2;; --rom) rom=$2;; --language) language=$2;; esac
            shift 2 ;;
        *) args+=("$1"); shift ;;
    esac
done
case "$region" in ''|usa|eu|jp) ;; *) message 'Select region usa, eu, or jp.'; exit 2;; esac
case "$language" in ''|en|fr|de|ja) ;; *) message 'Select language en, fr, de, or ja.'; exit 2;; esac
if [[ -z "$region" ]]; then
    case "$language" in fr|de) region=eu;; ja) region=jp;; esac
fi
for tool in python3; do
    if ! command -v "$tool" >/dev/null; then message "Missing $tool. See README.txt for package requirements."; exit 1; fi
done

if "$check_update"; then
    python3 "$root/scripts/omni-update.py" "$root" --manual || true
    exit 0
fi
if [[ -f "$root/scripts/omni-update.py" ]]; then
    python3 "$root/scripts/omni-update.py" "$root" || true
fi
game_dir="$root/game"
if [[ ! -e "$game_dir" && ! -L "$game_dir" ]]; then mkdir -- "$game_dir"; fi
profiles="$local_build/profiles"
identify() { python3 "$root/scripts/prepare-region.py" identify "$1"; }
if [[ -n "$rom" ]]; then
    [[ "$rom" == /* ]] || rom="$caller/$rom"
    actual=$(identify "$rom") || { message 'Not a verified clean USA, European, or Japanese ROM.'; exit 1; }
    [[ -z "$region" || "$region" == "$actual" ]] || { message "Selected ROM is $actual, not $region."; exit 1; }
    region=$actual
else
    ready() { [[ -x "$profiles/$1/BOF1R-game" && -f "$profiles/$1/game.toml" ]]; }
    options=()
    lookup=()
    for code in usa eu jp; do
        if ready "$code"; then options+=("$code"); lookup+=(""); fi
    done
    while IFS=$'\t' read -r code path; do
        ready "$code" && continue
        options+=("$code")
        lookup+=("$path")
    done < <(python3 "$root/scripts/omni-catalog.py" "$root")
    if [[ "$language" == en && -z "$region" ]]; then
        region=eu
        for code in "${options[@]}"; do
            if [[ "$code" == usa ]]; then region=usa; break; fi
        done
        if (( ${#options[@]} == 0 )); then region=; fi
    fi
    choices=()
    for ((i=0; i<${#options[@]}; ++i)); do
        [[ -z "$region" || "${options[i]}" == "$region" ]] && choices+=("$i")
    done
    if (( ${#choices[@]} == 1 )); then
        selected=${choices[0]}
    elif (( ${#choices[@]} > 1 )); then
        labels=()
        for i in "${choices[@]}"; do
            case "${options[i]}" in usa) label='USA';; eu) label='Europe (Regional Preview)';; jp) label='Japan (Regional Preview)';; esac
            if [[ -n "${lookup[i]}" ]]; then label="$label: ${lookup[i]##*/}"; fi
            labels+=("$i" "$label")
        done
        case "$gui" in
            zenity) selected=$(zenity --list --title="$title" --text='Choose a game' --column=Index --column=Region --hide-column=1 "${labels[@]}") || exit 0 ;;
            mac)
                items=()
                for ((i=0; i<${#labels[@]}; i+=2)); do items+=("${labels[i]}: ${labels[i+1]}"); done
                response=$(osascript -e 'on run argv' -e 'set ch to choose from list argv with prompt "Choose a Breath of Fire game"' -e 'if ch is false then error number -128' -e 'return item 1 of ch' -e 'end run' "${items[@]}") || exit 0
                selected=${response%%:*} ;;
            *)
                for ((i=0; i<${#labels[@]}; i+=2)); do printf '%s: %s\n' "${labels[i]}" "${labels[i+1]}" >&2; done
                if [[ ! -t 0 ]]; then message 'More than one game is available; pass --region or --rom.'; exit 1; fi
                read -r -p 'Choose a game: ' selected ;;
        esac
        match=false
        for i in "${choices[@]}"; do [[ "$i" == "$selected" ]] && match=true; done
        if ! $match; then message 'Invalid game selection.'; exit 1; fi
    else
        selected=
    fi
    if [[ -n "$selected" ]]; then
        region=${options[selected]}
        rom=${lookup[selected]}
    else
        if [[ "$gui" == tty && ! -t 0 ]]; then message 'Place a verified ROM in game/ or pass --rom.'; exit 1; fi
        rom=$(pick 'Select a clean USA, European, or Japanese ROM (.gba or .zip)') || exit 0
        actual=$(identify "$rom") || { message 'Not a verified clean USA, European, or Japanese ROM.'; exit 1; }
        [[ -z "$region" || "$region" == "$actual" ]] || { message "Selected ROM is $actual, not $region."; exit 1; }
        region=$actual
    fi
fi
case "$region:$language" in
    *:|usa:en|eu:en|eu:fr|eu:de|jp:ja) ;;
    *) message 'The selected ROM does not contain that language.'; exit 1;;
esac
profile="$profiles/$region"
game_exe="$profile/BOF1R-game"
launch() {
    if [[ "${BOF1R_OMNI_BUILD_ONLY:-}" == 1 ]]; then exit 0; fi
    export BOF1R_OMNI_REGION="$region"
    launcher="$root/BOF1R.exe"
    if [[ -x "$root/BOF1R.command" ]]; then launcher="$root/BOF1R.command"; fi
    export BOF1R_OMNI_LAUNCHER="${BOF1R_OMNI_LAUNCHER:-$launcher}"
    export BOF1R_OMNI_ROOT="$root"
    export BOF1R_OMNI_APP="$root"
    unset BOF1R_OMNI_GAME_CONFIG
    if [[ -f "$root/scripts/omni-update.py" ]]; then
        update_args=()
        if [[ -n "$rom" ]]; then update_args=(--rom "$rom"); fi
        update=$(python3 "$root/scripts/omni-update.py" "$root" --activate "$region" "${update_args[@]}" || true)
        if [[ -n "$update" ]]; then
            IFS=$'\t' read -r next_app next_game next_config <<<"$update"
            if [[ -x "$next_game" && -f "$next_config" ]]; then
                export BOF1R_OMNI_APP="$next_app" BOF1R_OMNI_GAME_CONFIG="$next_config"
                game_exe=$next_game
            fi
        fi
    fi
    if [[ -n "$language" ]]; then export BOF1R_OMNI_LANGUAGE="$language"; else unset BOF1R_OMNI_LANGUAGE; fi
    exec "$game_exe" "${args[@]}"
}
if [[ -x "$game_exe" && -f "$profile/game.toml" ]]; then launch; fi
for tool in cmake ninja c++; do
    if ! command -v "$tool" >/dev/null; then message "Missing $tool. See README.txt for package requirements."; exit 1; fi
done
mkdir -p "$local_build"
exec 9>"$local_build/setup.lock"
if ! python3 -c 'import fcntl; fcntl.flock(9, fcntl.LOCK_EX | fcntl.LOCK_NB)' 2>/dev/null; then
    message 'Setup is already running.'
    exit 1
fi
if [[ -x "$game_exe" && -f "$profile/game.toml" ]]; then exec 9>&-; launch; fi
if [[ ! -f "$framework/CMakeLists.txt" ]]; then message 'Extract the complete release ZIP before starting setup.'; exit 1; fi
mkdir -p "$profile/Saves" "$root/Saves"
generated="$profile/recompiled"
stage="$profile/stage"
build_dir="$profile/build"
local_patch="$input_root/$patch"
bios_config="$framework/bios/gba_bios.toml"
bios_name=gba_bios.bin
if [[ -f "$root/preparation/open-gba-bios.bin" || -f "$root/preparation/private-rom-only" || "$region" != usa ]]; then
    bios_name=open-gba-bios.bin
    bios_config="$root/preparation/open_bios.reference.toml"
    if [[ ! -f "$root/preparation/$bios_name" || ! -f "$bios_config" ]]; then
        message 'The packaged open GBA BIOS is missing.'
        exit 1
    fi
fi
if [[ "$region" == usa ]]; then
    if [[ -f "$root/preparation/private-rom-only" ]]; then
        local_patch="$root/preparation/$patch"
        [[ -f "$local_patch" ]] || { message 'The private package is missing Improved 2.2.'; exit 1; }
    else
        if [[ ! -f "$local_patch" && ! -f "$input_root/$patch_archive" ]]; then
            local_patch=$(pick 'Select the Improved patch (.ips or .7z)') || exit 0
        elif [[ ! -f "$local_patch" ]]; then
            local_patch="$input_root/$patch_archive"
        fi
        if [[ "$local_patch" == *.[7][zZ] ]]; then
            if command -v 7zz >/dev/null; then zip_tool=7zz; elif command -v 7z >/dev/null; then zip_tool=7z
            else message 'Install 7-Zip or provide the extracted IPS patch.'; exit 1; fi
            # A unique staging path never overwrites a previous input.
            patch_tmp=$(mktemp "$profile/improved-XXXXXX")
            "$zip_tool" x -so "$local_patch" "$patch" >"$patch_tmp"
            local_patch=$patch_tmp
        fi
        if [[ "$bios_name" == gba_bios.bin && ! -f "$root/$bios_name" ]]; then
            bios=$(pick 'Select your GBA BIOS (.bin)') || exit 0
            (set -o noclobber; cat "$bios" >"$root/$bios_name") || { message 'Could not import the BIOS.'; exit 1; }
        fi
    fi
fi

for cache_dir in "$local_build/recompiler" "$build_dir"; do
    if [[ -f "$cache_dir/CMakeCache.txt" ]] && ! grep -qF "$root" "$cache_dir/CMakeCache.txt"; then
        message 'Build cache belongs to another install. Use a new install folder.'
        exit 1
    fi
done
jobs=$(getconf _NPROCESSORS_ONLN 2>/dev/null || printf 2)
if (( jobs > 4 )); then jobs=4; fi
build() (
    set -e
    exec 3>&1 >"$profile/setup.log" 2>&1
    printf '8\n#Verifying game files\n' >&3
    patched="$profile/game-data/bof1_improved_$region.gba"
    case "$region" in
        usa)
            python3 scripts/prepare-assets.py "$root" "$profile/game-data" "$local_patch" "$rom"
            sed 's|path = "Saves/|path = "../../../Saves/|' "$root/game.toml" >"$profile/game.toml"
            if [[ "$bios_name" == open-gba-bios.bin ]]; then
                python3 -c 'import pathlib,sys; p=pathlib.Path(sys.argv[1]); p.write_text(p.read_text().replace("game-data/gba_bios.bin","game-data/open-gba-bios.bin").replace("300c20df6731a33952ded8c436f7f186d25d3492","2e41f9d30ecdf1c4540edf89ac16f49bf327edb7"))' "$profile/game.toml"
            fi
            ;;
        eu|jp)
            patched="$profile/game-data/omni-$region.gba"
            python3 scripts/prepare-region.py prepare "$rom" "$patched"
            cp -- "$root/profiles/$region.toml" "$profile/game.toml"
            python3 - "$root/preparation/$bios_name" "$profile/game-data/$bios_name" <<'PYBIOS'
import hashlib
import pathlib
import sys
source, dest = map(pathlib.Path, sys.argv[1:])
data = source.read_bytes()
if hashlib.sha1(data).hexdigest() != "2e41f9d30ecdf1c4540edf89ac16f49bf327edb7":
    raise SystemExit("Unexpected open GBA BIOS identity.")
if dest.exists():
    if dest.read_bytes() != data:
        raise SystemExit("Cached BIOS identity differs from the packaged BIOS.")
else:
    with dest.open("xb") as target:
        target.write(data)
PYBIOS
            ;;
    esac
    cp -- "$root/config.ini" "$profile/config.ini"
    printf '20\n#Building the recompiler\n' >&3
    cmake -S "$framework" -B "$local_build/recompiler" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DGBARECOMP_TOMLPP_INCLUDE_DIR="$root/preparation/tomlplusplus"
    cmake --build "$local_build/recompiler" --target gba_recompile --parallel "$jobs"
    recompiler="$local_build/recompiler/gba_recompile"
    printf '40\n#Recompiling the ROM and BIOS\n' >&3
    "$recompiler" --rom "$patched" --config "$profile/game.toml" --out "$generated/generated"
    "$recompiler" --bios "$profile/game-data/$bios_name" --config "$bios_config" --out "$generated/bios"
    printf '65\n#Building the game\n' >&3
    cmake -S "$root" -B "$build_dir" -G Ninja -DCMAKE_BUILD_TYPE=Release \
        -DGBARECOMP_ROOT="$framework" -DBOF1R_RECOMP_OUTPUT="$generated" \
        -DBOF1R_OMNI_REGION="$region" -DGBARECOMP_GENERATED_BIOS_DIR="$generated/bios" -DCMAKE_RUNTIME_OUTPUT_DIRECTORY="$stage"
    cmake --build "$build_dir" --target BOF1R --parallel "$jobs"
    test -x "$stage/BOF1R.exe"
    if [[ ! -e "$profile/source-rom.txt" ]]; then
        (set -o noclobber; printf '%s\n' "$rom" >"$profile/source-rom.txt")
    fi
    cp -- "$stage/BOF1R.exe" "$game_exe"
    printf '100\n#Setup complete\n' >&3
)
set +e
if [[ "$gui" == zenity ]]; then
    build | {
        zenity --progress --title="$title" --text='Preparing setup...' --percentage=0 --auto-close --no-cancel || true
        cat >/dev/null
    }
else
    build | sed -n 's/^#//p'
fi
result=$?
if (( result != 0 )); then message "Setup failed. See LocalBuild/profiles/$region/setup.log and try again."; exit "$result"; fi
exec 9>&-
launch
