// BOF1R Launcher - first-run setup, update checks, incremental builds.
//
// One window, no console popups: every child process (git, PowerShell,
// the game) is started hidden or detached, and build progress streams
// into the progress bar from marker lines the build script prints
// (##PHASE <pct> <label>) plus ninja's own [n/m] step lines.
//
// Update policy (the point of this launcher): after `git pull`, the
// changed files decide the build scope -
//   only src/ changed        -> fast build (cmake only, seconds)
//   docs/assets only         -> no build at all
//   anything else            -> full build script (recompile etc.)
// First run: any missing game files (ROM zip, patch archive, BIOS, CLI
// zip) are picked with file dialogs and copied in, then a full build.
//
// The build script compiles this file to BOF1R-Launcher.exe in the
// project root. If that exe is locked (this launcher is running an
// update), the new build lands as BOF1R-Launcher.new.exe and is swapped
// in when this window closes.

#include <windows.h>
#include <commdlg.h>
#include <commctrl.h>

#include <cstdio>
#include <cstring>
#include <string>
#include <thread>
#include <vector>

namespace {

HWND g_wnd = nullptr;
HWND g_status = nullptr;
HWND g_phase = nullptr;
HWND g_bar = nullptr;
HWND g_play = nullptr;
HWND g_action = nullptr;
std::wstring g_root;  // project root = this exe's folder
bool g_busy = false;
bool g_setup_needed = false;
bool g_update_available = false;
bool g_swap_pending = false;
std::vector<std::wstring> g_changed;  // files changed by the pending update

constexpr UINT kMsgProgress = WM_APP + 1;  // wParam = pct, lParam = phase text
constexpr UINT kMsgStatus = WM_APP + 2;    // lParam = status text
constexpr UINT kMsgJobDone = WM_APP + 3;   // wParam = ok, lParam = message text

std::wstring* Dup(const std::wstring& s) { return new std::wstring(s); }

void PostStatus(const std::wstring& s) {
    PostMessageW(g_wnd, kMsgStatus, 0, reinterpret_cast<LPARAM>(Dup(s)));
}
void PostProgress(int pct, const std::wstring& phase) {
    PostMessageW(g_wnd, kMsgProgress, static_cast<WPARAM>(pct),
                 reinterpret_cast<LPARAM>(Dup(phase)));
}
void PostDone(bool ok, const std::wstring& msg) {
    PostMessageW(g_wnd, kMsgJobDone, ok ? 1 : 0,
                 reinterpret_cast<LPARAM>(Dup(msg)));
}

std::wstring Join(const std::wstring& a, const std::wstring& b) {
    return a + L"\\" + b;
}
bool Exists(const std::wstring& path) {
    return GetFileAttributesW(path.c_str()) != INVALID_FILE_ATTRIBUTES;
}
std::wstring ExeDir() {
    wchar_t buf[MAX_PATH];
    GetModuleFileNameW(nullptr, buf, MAX_PATH);
    std::wstring p(buf);
    return p.substr(0, p.find_last_of(L"\\"));
}

// Runs a command hidden, streaming each output line to `on_line`.
// Returns the exit code, or -1 if the process could not be started.
int RunHidden(const std::wstring& cmdline, const std::wstring& cwd,
              void (*on_line)(const std::string&) = nullptr) {
    SECURITY_ATTRIBUTES sa{sizeof(sa), nullptr, TRUE};
    HANDLE read_pipe = nullptr, write_pipe = nullptr;
    CreatePipe(&read_pipe, &write_pipe, &sa, 0);
    SetHandleInformation(read_pipe, HANDLE_FLAG_INHERIT, 0);
    STARTUPINFOW si{};
    si.cb = sizeof(si);
    si.dwFlags = STARTF_USESTDHANDLES;
    si.hStdOutput = write_pipe;
    si.hStdError = write_pipe;
    si.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    PROCESS_INFORMATION pi{};
    std::wstring cmd = cmdline;
    BOOL ok = CreateProcessW(nullptr, cmd.data(), nullptr, nullptr, TRUE,
                             CREATE_NO_WINDOW, nullptr,
                             cwd.empty() ? nullptr : cwd.c_str(), &si, &pi);
    CloseHandle(write_pipe);
    if (!ok) {
        CloseHandle(read_pipe);
        return -1;
    }
    std::string pending;
    char buf[4096];
    DWORD n = 0;
    while (ReadFile(read_pipe, buf, sizeof(buf), &n, nullptr) && n > 0) {
        pending.append(buf, n);
        std::size_t pos;
        while ((pos = pending.find('\n')) != std::string::npos) {
            std::string line = pending.substr(0, pos);
            pending.erase(0, pos + 1);
            if (!line.empty() && line.back() == '\r') line.pop_back();
            if (on_line) on_line(line);
        }
    }
    if (on_line && !pending.empty()) on_line(pending);
    WaitForSingleObject(pi.hProcess, INFINITE);
    DWORD code = 0;
    GetExitCodeProcess(pi.hProcess, &code);
    CloseHandle(pi.hProcess);
    CloseHandle(pi.hThread);
    CloseHandle(read_pipe);
    return static_cast<int>(code);
}

std::string* g_capture_sink = nullptr;
void CaptureLine(const std::string& s) {
    *g_capture_sink += s;
    *g_capture_sink += '\n';
}

std::wstring RunCapture(const std::wstring& cmdline, const std::wstring& cwd,
                        int* exit_code) {
    std::string out;
    g_capture_sink = &out;
    *exit_code = RunHidden(cmdline, cwd, &CaptureLine);
    g_capture_sink = nullptr;
    std::wstring w;
    w.assign(out.begin(), out.end());
    return w;
}

std::vector<std::wstring> Lines(const std::wstring& text) {
    std::vector<std::wstring> out;
    std::size_t start = 0;
    while (start < text.size()) {
        std::size_t pos = text.find(L'\n', start);
        std::wstring line = text.substr(start, pos == std::wstring::npos
                                                   ? std::wstring::npos
                                                   : pos - start);
        if (!line.empty() && line.back() == L'\r') line.pop_back();
        if (!line.empty()) out.push_back(line);
        if (pos == std::wstring::npos) break;
        start = pos + 1;
    }
    return out;
}

std::wstring Trim(const std::wstring& s) {
    std::size_t a = s.find_first_not_of(L" \t\r\n");
    std::size_t b = s.find_last_not_of(L" \t\r\n");
    return a == std::wstring::npos ? L"" : s.substr(a, b - a + 1);
}

// ---- build progress streaming -------------------------------------------

int g_phase_lo = 0, g_phase_hi = 100;
void BuildLine(const std::string& line) {
    if (line.rfind("##PHASE ", 0) == 0) {
        // "##PHASE <pct> <label>" or "##PHASE <lo>-<hi> <label>" (a range
        // the ninja [n/m] lines below interpolate across).
        int lo = 0, hi = 0;
        char label[128] = {};
        if (std::sscanf(line.c_str(), "##PHASE %d-%d %127[^\n]", &lo, &hi,
                        label) == 3) {
            g_phase_lo = lo;
            g_phase_hi = hi;
            std::wstring w(label, label + std::strlen(label));
            PostProgress(lo, w);
        } else if (std::sscanf(line.c_str(), "##PHASE %d %127[^\n]", &lo,
                               label) >= 1) {
            g_phase_lo = g_phase_hi = lo;
            std::wstring w(label, label + std::strlen(label));
            PostProgress(lo, w);
        }
        return;
    }
    // ninja/cmake step lines: "[12/345] Building ..."
    int done = 0, total = 0;
    if (std::sscanf(line.c_str(), "[%d/%d]", &done, &total) == 2 && total > 0 &&
        g_phase_hi > g_phase_lo) {
        int pct = g_phase_lo + (g_phase_hi - g_phase_lo) * done / total;
        PostProgress(pct, L"Building...");
    }
}

// ---- project state --------------------------------------------------------

const wchar_t* kRequiredFiles[] = {
    L"Breath of Fire (USA).zip",
    L"Breath of Fire Improved (GBA) - RHDN 3214.7z",
    L"gba_bios.bin",
    L"gbarecomp-cli-windows-x86_64.zip",
};

std::vector<std::wstring> MissingFiles() {
    std::vector<std::wstring> out;
    for (const wchar_t* f : kRequiredFiles) {
        if (!Exists(Join(g_root, f))) out.push_back(f);
    }
    return out;
}

bool GameBuilt() { return Exists(Join(g_root, L"BOF1R.exe")); }

std::wstring Git(const std::wstring& args, int* code) {
    return RunCapture(L"git -C \"" + g_root + L"\" " + args, g_root, code);
}

std::wstring ShortCommit() {
    int code = -1;
    std::wstring out = Git(L"rev-parse --short HEAD", &code);
    return code == 0 ? Trim(out) : L"unknown";
}

void WriteIniCommit(const std::wstring& commit) {
    WritePrivateProfileStringW(L"build", L"commit", commit.c_str(),
                               Join(g_root, L"launcher.ini").c_str());
}

// ---- jobs (worker thread) -------------------------------------------------

void JobCheck() {
    PostStatus(L"Checking for updates...");
    int code = -1;
    Git(L"fetch origin", &code);
    if (code != 0) {
        PostDone(true, L"Couldn't check for updates (offline?). "
                       L"You can still play.");
        return;
    }
    int c1 = -1, c2 = -1;
    std::wstring head = Trim(Git(L"rev-parse HEAD", &c1));
    std::wstring remote = Trim(Git(L"rev-parse origin/main", &c2));
    if (c1 != 0 || c2 != 0 || head.empty() || remote.empty()) {
        PostDone(true, L"Couldn't read the repository state. "
                       L"You can still play.");
        return;
    }
    if (head == remote) {
        g_update_available = false;
        PostDone(true, L"Up to date.");
        return;
    }
    int c3 = -1;
    g_changed = Lines(Git(L"diff --name-only " + head + L".." + remote, &c3));
    g_update_available = true;
    PostDone(true, L"Update available: " +
                       std::to_wstring(g_changed.size()) +
                       L" file(s) changed. Press Update.");
}

enum class BuildKind { Fast, Full };

void JobBuild(BuildKind kind, const std::wstring& done_msg) {
    g_phase_lo = g_phase_hi = 0;
    std::wstring cmd =
        L"powershell.exe -NoProfile -ExecutionPolicy Bypass -File \"" +
        Join(g_root, L"start_bof1r_recomp.ps1") + L"\"";
    if (kind == BuildKind::Fast) cmd += L" -FastBuild";
    int code = RunHidden(cmd, g_root, &BuildLine);
    if (code != 0) {
        PostDone(false, kind == BuildKind::Fast
                            ? L"Fast build failed - try a full rebuild "
                              L"from the build script."
                            : L"Build failed. Run start_bof1r_recomp.ps1 "
                              L"manually to see the error.");
        return;
    }
    WriteIniCommit(ShortCommit());
    PostProgress(100, L"Done");
    PostDone(true, done_msg);
}

void JobUpdate() {
    PostStatus(L"Downloading update...");
    int code = -1;
    Git(L"pull --ff-only", &code);
    if (code != 0) {
        PostDone(false, L"Update download failed (local changes in the "
                        L"project folder?). Resolve with git, then retry.");
        return;
    }
    g_update_available = false;
    bool any_build = false, full = false;
    for (const std::wstring& f : g_changed) {
        if (f.rfind(L"src/", 0) == 0) {
            any_build = true;
        } else if (f == L"game.toml" || f == L"CMakeLists.txt" ||
                   f == L"start_bof1r_recomp.ps1" ||
                   f.rfind(L"patches/", 0) == 0 ||
                   f.rfind(L"launcher/", 0) == 0) {
            any_build = true;
            full = true;
        }
    }
    g_changed.clear();
    if (!any_build) {
        WriteIniCommit(ShortCommit());
        PostDone(true, L"Updated - no rebuild needed.");
        return;
    }
    PostStatus(full ? L"Updating (full build)..." : L"Updating (fast build)...");
    JobBuild(full ? BuildKind::Full : BuildKind::Fast, L"Updated and rebuilt.");
}

void JobSetup(const std::vector<std::wstring>& copies) {
    for (const std::wstring& pair : copies) {
        std::size_t sep = pair.find(L'\n');
        CopyFileW(pair.substr(0, sep).c_str(), pair.substr(sep + 1).c_str(),
                  FALSE);
    }
    PostStatus(L"First-time build (this takes a while)...");
    JobBuild(BuildKind::Full, L"Setup complete - press Play!");
}

// ---- UI -------------------------------------------------------------------

void RefreshUi() {
    g_setup_needed = !MissingFiles().empty() || !GameBuilt();
    SetWindowTextW(g_play, L"Play");
    EnableWindow(g_play, !g_busy && GameBuilt());
    if (g_busy) {
        SetWindowTextW(g_action, L"Working...");
        EnableWindow(g_action, FALSE);
    } else if (g_setup_needed) {
        SetWindowTextW(g_action, L"Set up BOF1R...");
        EnableWindow(g_action, TRUE);
    } else if (g_update_available) {
        SetWindowTextW(g_action, L"Update");
        EnableWindow(g_action, TRUE);
    } else {
        SetWindowTextW(g_action, L"Check for updates");
        EnableWindow(g_action, TRUE);
    }
    if (!g_busy) {
        std::wstring s = L"BOF1R - Breath of Fire (GBA) recomp\nCommit: " +
                         ShortCommit();
        if (g_setup_needed) {
            s += L"\nSetup needed: game files or the built game are missing.";
        }
        SetWindowTextW(g_status, s.c_str());
    }
}

void StartJob(void (*job)()) {
    g_busy = true;
    RefreshUi();
    std::thread(job).detach();
}

bool PickFile(const std::wstring& title, const std::wstring& filter,
              std::wstring* out) {
    wchar_t buf[MAX_PATH] = {};
    OPENFILENAMEW ofn{};
    ofn.lStructSize = sizeof(ofn);
    ofn.hwndOwner = g_wnd;
    ofn.lpstrTitle = title.c_str();
    ofn.lpstrFilter = filter.c_str();
    ofn.lpstrFile = buf;
    ofn.nMaxFile = MAX_PATH;
    ofn.Flags = OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST;
    if (!GetOpenFileNameW(&ofn)) return false;
    *out = buf;
    return true;
}

void OnAction() {
    if (g_busy) return;
    if (g_setup_needed) {
        std::vector<std::wstring> copies;
        for (const std::wstring& name : MissingFiles()) {
            std::wstring picked;
            std::wstring filter = L"All files\0*.*\0";
            if (name.find(L".zip") != std::wstring::npos)
                filter = L"ZIP archives\0*.zip\0All files\0*.*\0";
            else if (name.find(L".7z") != std::wstring::npos)
                filter = L"7z archives\0*.7z\0All files\0*.*\0";
            else if (name.find(L".bin") != std::wstring::npos)
                filter = L"BIOS files\0*.bin\0All files\0*.*\0";
            if (!PickFile(L"Find: " + name, filter, &picked)) {
                SetWindowTextW(g_status,
                               (L"Setup stopped - missing: " + name).c_str());
                return;
            }
            copies.push_back(picked + L"\n" + Join(g_root, name));
        }
        g_busy = true;
        RefreshUi();
        std::thread([copies] { JobSetup(copies); }).detach();
        return;
    }
    if (g_update_available) {
        StartJob(JobUpdate);
        return;
    }
    StartJob(JobCheck);
}

void OnPlay() {
    std::wstring exe = Join(g_root, L"BOF1R.exe");
    STARTUPINFOW si{sizeof(si)};
    PROCESS_INFORMATION pi{};
    std::wstring cmd = L"\"" + exe + L"\"";
    if (CreateProcessW(exe.c_str(), cmd.data(), nullptr, nullptr, FALSE, 0,
                       nullptr, g_root.c_str(), &si, &pi)) {
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
        DestroyWindow(g_wnd);
    } else {
        MessageBoxW(g_wnd, L"Could not start BOF1R.exe.", L"BOF1R Launcher",
                    MB_ICONERROR);
    }
}

void ScheduleSwap() {
    std::wstring fresh = Join(g_root, L"BOF1R-Launcher.new.exe");
    if (!Exists(fresh)) return;
    std::wstring target = Join(g_root, L"BOF1R-Launcher.exe");
    std::wstring cmd = L"cmd.exe /c timeout /t 2 /nobreak >nul & move /y \"" +
                       fresh + L"\" \"" + target + L"\"";
    STARTUPINFOW si{sizeof(si)};
    PROCESS_INFORMATION pi{};
    if (CreateProcessW(nullptr, cmd.data(), nullptr, nullptr, FALSE,
                       CREATE_NO_WINDOW, nullptr, g_root.c_str(), &si, &pi)) {
        CloseHandle(pi.hProcess);
        CloseHandle(pi.hThread);
    }
}

LRESULT CALLBACK WndProc(HWND wnd, UINT msg, WPARAM wp, LPARAM lp) {
    switch (msg) {
        case WM_CREATE: return 0;
        case WM_COMMAND:
            if (LOWORD(wp) == 104) OnPlay();
            if (LOWORD(wp) == 105) OnAction();
            return 0;
        case kMsgProgress: {
            int pct = static_cast<int>(wp);
            auto* phase = reinterpret_cast<std::wstring*>(lp);
            SendMessageW(g_bar, PBM_SETPOS, pct, 0);
            SetWindowTextW(g_phase, phase->c_str());
            delete phase;
            return 0;
        }
        case kMsgStatus: {
            auto* s = reinterpret_cast<std::wstring*>(lp);
            SetWindowTextW(g_status, s->c_str());
            delete s;
            return 0;
        }
        case kMsgJobDone: {
            auto* s = reinterpret_cast<std::wstring*>(lp);
            g_busy = false;
            if (Exists(Join(g_root, L"BOF1R-Launcher.new.exe")))
                g_swap_pending = true;
            RefreshUi();
            if (wp == 0) {
                MessageBoxW(g_wnd, s->c_str(), L"BOF1R Launcher",
                            MB_ICONERROR);
            } else if (!s->empty()) {
                wchar_t cur[512];
                GetWindowTextW(g_status, cur, 512);
                SetWindowTextW(g_status,
                               (std::wstring(cur) + L"\n" + *s).c_str());
            }
            delete s;
            return 0;
        }
        case WM_CLOSE:
            if (g_swap_pending) ScheduleSwap();
            DestroyWindow(wnd);
            return 0;
        case WM_DESTROY:
            PostQuitMessage(0);
            return 0;
    }
    return DefWindowProcW(wnd, msg, wp, lp);
}

}  // namespace

int WINAPI WinMain(HINSTANCE inst, HINSTANCE, LPSTR, int show) {
    g_root = ExeDir();
    INITCOMMONCONTROLSEX icc{sizeof(icc), ICC_PROGRESS_CLASS};
    InitCommonControlsEx(&icc);
    WNDCLASSW wc{};
    wc.lpfnWndProc = WndProc;
    wc.hInstance = inst;
    wc.lpszClassName = L"BOF1RLauncher";
    wc.hbrBackground = reinterpret_cast<HBRUSH>(COLOR_WINDOW + 1);
    wc.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));  // IDC_ARROW
    RegisterClassW(&wc);
    g_wnd = CreateWindowExW(0, wc.lpszClassName, L"BOF1R Launcher",
                            WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU |
                                WS_MINIMIZEBOX,
                            CW_USEDEFAULT, CW_USEDEFAULT, 480, 300, nullptr,
                            nullptr, inst, nullptr);
    HFONT font = static_cast<HFONT>(GetStockObject(DEFAULT_GUI_FONT));
    auto make = [&](const wchar_t* cls, const wchar_t* text, DWORD style,
                    int x, int y, int w, int h, int id) {
        HWND c = CreateWindowExW(0, cls, text, WS_CHILD | WS_VISIBLE | style,
                                 x, y, w, h, g_wnd,
                                 reinterpret_cast<HMENU>(
                                     static_cast<INT_PTR>(id)),
                                 inst, nullptr);
        SendMessageW(c, WM_SETFONT, reinterpret_cast<WPARAM>(font), TRUE);
        return c;
    };
    g_status = make(L"STATIC", L"", 0, 16, 14, 432, 58, 101);
    g_phase = make(L"STATIC", L"", 0, 16, 84, 432, 18, 102);
    g_bar = make(PROGRESS_CLASSW, L"", PBS_SMOOTH, 16, 106, 432, 20, 103);
    g_play = make(L"BUTTON", L"Play", BS_DEFPUSHBUTTON, 16, 150, 210, 36, 104);
    g_action = make(L"BUTTON", L"Check for updates", 0, 238, 150, 210, 36, 105);
    make(L"STATIC",
         L"Updates rebuild only what changed: game code = quick build, "
         L"settings/patches = full build. No console windows.",
         0, 16, 206, 432, 40, 106);
    ShowWindow(g_wnd, show);
    RefreshUi();
    if (!g_setup_needed) StartJob(JobCheck);
    MSG m;
    while (GetMessageW(&m, nullptr, 0, 0) > 0) {
        TranslateMessage(&m);
        DispatchMessageW(&m);
    }
    return 0;
}
