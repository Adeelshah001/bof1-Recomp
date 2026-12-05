#!/usr/bin/env python3
"""Exercise the staged engine's controller settings writer using synthetic INI files."""
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def source_between(src, start, end):
    first = src.index(start)
    return src[first:src.index(end, first)]


def main():
    host = (Path(sys.argv[1]) / 'src/runtime/host_window.cpp').read_text(encoding='utf-8')
    work = Path(tempfile.mkdtemp(prefix='BOF1R controller config '))
    cpp = work / 'check.cpp'
    cpp.write_text(
        r'''
#include <array>
#include <cassert>
#include <charconv>
#include <chrono>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#include <string_view>
#ifdef _WIN32
#include <windows.h>
#define SDL_strncasecmp _strnicmp
#else
#include <strings.h>
#define SDL_strncasecmp strncasecmp
#endif
constexpr int SDL_CONTROLLER_BUTTON_MAX = 21, SDL_CONTROLLER_AXIS_MAX = 6;
constexpr int SDL_CONTROLLER_AXIS_LEFTX = 0, SDL_CONTROLLER_AXIS_LEFTY = 1;
constexpr int kDefaultPadBinds[] = {1,2,5,7,15,14,12,13,11,10};
using SDL_GameControllerAxis = int;
SDL_GameControllerAxis SDL_GameControllerGetAxis(const int* controller, SDL_GameControllerAxis axis) {
    return controller[axis];
}
struct Backend {
    std::string input_config_dir;
    int pad_bind[10];
    std::array<int, 10> pad_alt{};
    int bind_sc[10]{}, bind_alt_sc[10]{};
    const int* controller = nullptr;
    std::array<int, SDL_CONTROLLER_AXIS_MAX> controller_axis_direction{};
};
''' + source_between(host, 'constexpr int assist_pad_axis(', 'bool assist_pad_down(')
        + source_between(host, 'bool pad_bind_valid(', '// ── MC-WS-002')
        + source_between(host, 'const struct { const char* name; int bit; } kBindKeys[]', '// config.ini [KeyMap]')
        + source_between(host, 'int active_axis_direction(', 'void close_game_controller(')
        + source_between(host, 'int effective_pad_alt(', 'bool save_guest_binding(')
        + r'''
int main(int argc, char** argv) {
    assert(argc == 3 || argc == 4);
    int binding = -1;
    assert(parse_pad_bind("0", binding) && binding == 0);
    assert(parse_pad_bind("101", binding) && binding == 101);
    for (const char* bad : {"oops", "101x", "", "-1", "99999999999999"})
        assert(!parse_pad_bind(bad, binding));
    Backend state{argv[1], {101,2,3,4,5,6,7,8,9,10}};
    assert(!deliberate_axis(&state, -1, 32767));
    assert(!deliberate_axis(&state, 0, 15999));
    assert(deliberate_axis(&state, 0, 16000));
    assert(!deliberate_axis(&state, 0, 30000));
    assert(!deliberate_axis(&state, 0, 13000));
    assert(!deliberate_axis(&state, 0, 18500));
    assert(!deliberate_axis(&state, 0, 12000));
    assert(deliberate_axis(&state, 0, 18500));
    assert(deliberate_axis(&state, 0, -18500));
    const int held[]{21000, 0, 0, 0, 0, 0};
    state.controller = held;
    seed_controller_axes(&state);
    assert(!deliberate_axis(&state, 0, 19000));
    state.controller = nullptr;
    seed_controller_axes(&state);
    assert(deliberate_axis(&state, 0, 19000));

    bool alt = false;
    assert(guest_bind_key("a", "a", alt) && !alt);
    assert(guest_bind_key("A_AlT", "a", alt) && alt);
    assert(!guest_bind_key("a_alt_old", "a", alt));
    assert(!guest_bind_key("a_ALT ", "a", alt));
    assert(effective_pad_alt(4, kDefaultPadBinds[4], -1) == 101);
    assert(effective_pad_alt(4, kDefaultPadBinds[4], 0) == 0);
    assert(effective_pad_alt(4, 1, -1) == 0);
    assert(effective_pad_alt(4, 1, 101) == 101);
    state.pad_bind[4] = kDefaultPadBinds[4];
    state.pad_alt[4] = -1;
    assert(guest_alias_mask(&state, false, 3, 101) == ((1u << 4) | 1u));
    assert(guest_alias_mask(&state, true, 3, 101) == 0);
    assert(guest_alias_mask(&state, false, 0, 0) == 0);
    state.bind_alt_sc[2] = 8;
    state.bind_sc[0] = 8;
    assert(guest_alias_mask(&state, true, 0, 8) == (1u << 2));

    const bool keyboard = argc == 4 && std::strcmp(argv[3], "keyboard") == 0;
    const std::array<std::string, 10> keys{
        "Q", "J", "Right Shift", "Return", "Right", "Left", "Up", "Down", "V", "C",
    };
    const std::array<std::string, 10> pad_values{"101","2","3","4","5","6","7","8","9","10"};
    const std::array<std::string, 10> alt_values{keyboard ? "J" : "4", "","",
                                                "", keyboard ? "None" : "0"};
    assert(save_guest_binds(&state, keyboard ? "[player1]" : "[pad1]",
                           keyboard ? keys : pad_values, alt_values) ==
           (std::strcmp(argv[2], "ok") == 0));
}
''', encoding='utf-8')
    exe = work / 'check.exe'
    link = ['-static'] if os.name == 'nt' else []
    subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++20', *link, str(cpp), '-o', str(exe)], check=True)
    case = work / 'test profile'
    case.mkdir()
    path = case / 'keybinds.ini'
    unmodified = b'; header\r\n[player1]\r\na = Space\r\nb = J\r\n[unknown]\r\nx = KEEP'
    original = unmodified.replace(b'[unknown]', b'[PAD1]\r\na = 1\r\nA_ALT = 9\r\na_alt_old = KEEP PAD\r\n[unknown]')

    def save(should_succeed, **extra):
        subprocess.run([str(exe), str(case), 'ok' if should_succeed else 'fail'], check=True, **extra)

    save(True)
    assert path.read_bytes().startswith(b'[pad1]\na = 101\n')
    path.write_bytes(original)
    save(True)
    written = path.read_bytes()
    assert written.startswith(unmodified + b'\r\n[pad1]\r\na_alt_old = KEEP PAD\r\na = 101\r\n')
    assert written.endswith(b'a_alt = 4\r\nright_alt = 0\r\n')
    assert written.lower().count(b'[pad1]') == 1
    save(True)
    assert path.read_bytes() == written
    keyboard_case = work / 'key profile'
    keyboard_case.mkdir()
    key_ini = keyboard_case / 'keybinds.ini'
    unaffected = b'; header\x0d\x0a[PAD1]\x0d\x0aa = 101\x0d\x0a[unknown]\x0d\x0ax = KEEP'
    key_ini.write_bytes(unaffected.replace(b'[PAD1]',
        b'[player1]\x0d\x0aa = Space\x0d\x0a; retained\x0d\x0az = V\x0d\x0a[PAD1]'))
    for attempt in range(2):
        subprocess.run([str(exe), str(keyboard_case), 'ok', 'keyboard'], check=True)
        contents = key_ini.read_bytes()
        assert contents.startswith(unaffected + b'\x0d\x0a[player1]\x0d\x0a; retained\x0d\x0az = V\x0d\x0aa = Q\x0d\x0a')
        assert contents.lower().count(b'[player1]') == 1
        assert contents.endswith(b'a_alt = J\r\nright_alt = None\r\n')
        if attempt == 0:
            first = contents
        else:
            assert first == contents

    path.write_bytes(original)

    if os.name == 'nt':
        # A handle without FILE_SHARE_DELETE forces atomic replacement to fail.
        import ctypes
        from ctypes import wintypes
        kernel = ctypes.WinDLL('kernel32', use_last_error=True)
        create = kernel.CreateFileW
        create.argtypes = (wintypes.LPCWSTR, wintypes.DWORD, wintypes.DWORD, ctypes.c_void_p,
                           wintypes.DWORD, wintypes.DWORD, wintypes.HANDLE)
        create.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = (wintypes.HANDLE,)
        handle = create(str(path), 0x80000000, 3, None, 3, 0x80, None)
        if handle == ctypes.c_void_p(-1).value:
            raise ctypes.WinError(ctypes.get_last_error())
        try:
            save(False)
        finally:
            kernel.CloseHandle(handle)
    else:
        import resource
        import signal

        def short_write():
            signal.signal(signal.SIGXFSZ, signal.SIG_IGN)
            resource.setrlimit(resource.RLIMIT_FSIZE, (8, 8))

        save(False, preexec_fn=short_write)
        subprocess.run([str(exe), str(keyboard_case), 'fail', 'keyboard'],
                       check=True, preexec_fn=short_write)
        assert key_ini.read_bytes() == contents
        assert [p.stat().st_size for p in case.glob('keybinds.ini.tmp-*')] == [8]
        linked = work / 'linked profile'
        linked.mkdir()
        (linked / 'keybinds.ini').symlink_to(path)
        subprocess.run([str(exe), str(linked), 'fail'], check=True)
    assert path.read_bytes() == original
    assert list(case.glob('keybinds.ini.tmp-*'))
    print('PASS: keyboard/pad remaps persist, controller drift and held jitter are ignored, '
          'other settings survive and failed writes leave the live profile intact.')


if __name__ == '__main__':
    main()
