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
#include <cassert>
#include <charconv>
#include <chrono>
#include <cstdio>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <string>
#ifdef _WIN32
#include <windows.h>
#define SDL_strncasecmp _strnicmp
#else
#include <strings.h>
#define SDL_strncasecmp strncasecmp
#endif
constexpr int SDL_CONTROLLER_BUTTON_MAX = 21, SDL_CONTROLLER_AXIS_MAX = 6;
struct Backend { std::string input_config_dir; int pad_bind[10]; };
''' + source_between(host, 'bool pad_bind_valid(', '// ── MC-WS-002')
        + source_between(host, 'const struct { const char* name; int bit; } kBindKeys[]', '// config.ini [KeyMap]')
        + r'''
int main(int argc, char** argv) {
    assert(argc == 3);
    int binding = -1;
    assert(parse_pad_bind("0", binding) && binding == 0);
    assert(parse_pad_bind("101", binding) && binding == 101);
    for (const char* bad : {"oops", "101x", "", "-1", "99999999999999"})
        assert(!parse_pad_bind(bad, binding));
    const Backend state{argv[1], {101,2,3,4,5,6,7,8,9,10}};
    assert(save_pad_binds(&state) == (std::strcmp(argv[2], "ok") == 0));
}
''', encoding='utf-8')
    exe = work / 'check.exe'
    link = ['-static'] if os.name == 'nt' else []
    subprocess.run([os.environ.get('CXX', 'c++'), '-std=c++20', *link, str(cpp), '-o', str(exe)], check=True)
    case = work / 'test profile'
    case.mkdir()
    path = case / 'keybinds.ini'
    unmodified = b'; header\r\n[player1]\r\na = Space\r\nb = J\r\n[unknown]\r\nx = KEEP'
    original = unmodified.replace(b'[unknown]', b'[PAD1]\r\na = 1\r\n\r\n[unknown]')

    def save(should_succeed, **extra):
        subprocess.run([str(exe), str(case), 'ok' if should_succeed else 'fail'], check=True, **extra)

    save(True)
    assert path.read_bytes().startswith(b'[pad1]\na = 101\n')
    path.write_bytes(original)
    save(True)
    written = path.read_bytes()
    assert written.startswith(unmodified + b'\r\n[pad1]\r\na = 101\r\n')
    assert written.lower().count(b'[pad1]') == 1
    save(True)
    assert path.read_bytes() == written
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
        assert [p.stat().st_size for p in case.glob('keybinds.ini.tmp-*')] == [8]
        linked = work / 'linked profile'
        linked.mkdir()
        (linked / 'keybinds.ini').symlink_to(path)
        subprocess.run([str(exe), str(linked), 'fail'], check=True)
    assert path.read_bytes() == original
    assert list(case.glob('keybinds.ini.tmp-*'))
    print('PASS: remap creates and persists, preserves keyboard/other sections byte-for-byte, '
          'rejects invalid numbers and leaves original settings untouched on write/replace failure.')


if __name__ == '__main__':
    main()
