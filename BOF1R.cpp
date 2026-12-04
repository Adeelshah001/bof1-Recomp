#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <commdlg.h>
#include <shellapi.h>

#include <algorithm>
#include <cstdint>
#include <cstdio>
#include <cstring>
#include <cwchar>
#include <filesystem>
#include <fstream>
#include <iterator>
#include <memory>
#include <string>
#include <thread>
#include <utility>

namespace {

namespace fs = std::filesystem;

constexpr wchar_t kTitle[] = L"Breath of Fire Recomp";
constexpr COLORREF kBackground = RGB(31, 21, 20);
constexpr COLORREF kTrack = RGB(48, 30, 27);
constexpr COLORREF kBorder = RGB(125, 71, 50);
constexpr COLORREF kEmber = RGB(213, 121, 72);
constexpr COLORREF kGold = RGB(255, 186, 127);
constexpr COLORREF kCream = RGB(255, 239, 219);
constexpr COLORREF kMuted = RGB(209, 175, 160);
constexpr UINT kProgress = WM_APP + 1;
constexpr UINT kFinished = WM_APP + 2;
constexpr UINT kCompiling = WM_APP + 3;
constexpr UINT_PTR kCompileTimer = 1;
constexpr int kAction = 100;
constexpr int kBar = 101;
constexpr int kStatus = 102;
constexpr int kAssetCount = 4;

struct Asset {
    const wchar_t* destination;
    const wchar_t* picker;
    const wchar_t* filter;
};

constexpr Asset kAssets[kAssetCount] = {
    {L"Breath of Fire (USA).zip", L"Select your Breath of Fire (USA) ROM",
     L"GBA ROM or ZIP\0*.gba;*.zip\0"},
    {L"Breath of Fire Improved (GBA) - RHDN 3214.7z", L"Select the Breath of Fire Improved patch archive",
     L"7z archive\0*.7z\0"},
    {L"gba_bios.bin", L"Select your GBA BIOS", L"BIOS dump\0*.bin\0"},
    {L"gbarecomp-cli-windows-x86_64.zip", L"Select the GBARecomp Windows CLI archive",
     L"ZIP archive\0*.zip\0"},
};

struct Window {
    HWND handle{}, title{}, caption{}, percent{}, bar{}, status{}, action{};
    HFONT normal{}, heading{}, brand{};
    HBRUSH background{};
    fs::path root, dropped_rom;
    int dpi = 96, progress = 0;
    bool building = false, ready = false, omni = false;
    HANDLE build_job{};
    bool compiling = false, cancelling = false, close_after_cancel = false;
    ULONGLONG compile_started{};
    std::wstring omni_arguments;
};

Window ui;
enum BuildResult { Failed, Succeeded, Cancelled };

fs::path ExePath() {
    std::wstring path(32768, L'\0');
    DWORD size = GetModuleFileNameW(nullptr, path.data(), static_cast<DWORD>(path.size()));
    if (size == 0 || size == path.size()) return {};
    path.resize(size);
    return path;
}

fs::path Stage(const fs::path& root) { return root / L"LocalBuild" / L"bootstrap-staging"; }

std::wstring Quote(const fs::path& path) { return L"\"" + path.native() + L"\""; }

bool FileExists(const fs::path& path) {
    DWORD attributes = GetFileAttributesW(path.c_str());
    return attributes != INVALID_FILE_ATTRIBUTES && !(attributes & FILE_ATTRIBUTE_DIRECTORY);
}

bool RealDirectory(const fs::path& path) {
    DWORD attr = GetFileAttributesW(path.c_str());
    return attr != INVALID_FILE_ATTRIBUTES && (attr & FILE_ATTRIBUTE_DIRECTORY) &&
           !(attr & FILE_ATTRIBUTE_REPARSE_POINT);
}

bool HasLegacyRom() {
    return FileExists(ui.root / kAssets[0].destination) ||
           FileExists(ui.root / L"Breath of Fire (USA).gba");
}

fs::path FindDroppedRom() {
    const auto folder = ui.root / L"game";
    if (!RealDirectory(folder)) return {};
    std::error_code ec;
    fs::path candidate;
    for (fs::directory_iterator it(folder, ec), end; !ec && it != end; it.increment(ec)) {
        const auto& path = it->path();
        DWORD attr = GetFileAttributesW(path.c_str());
        if (attr == INVALID_FILE_ATTRIBUTES) return {};
        if (attr & (FILE_ATTRIBUTE_DIRECTORY | FILE_ATTRIBUTE_REPARSE_POINT)) continue;
        const auto ext = path.extension().native();
        if (_wcsicmp(ext.c_str(), L".gba") != 0 && _wcsicmp(ext.c_str(), L".zip") != 0) continue;
        if (!candidate.empty()) return {};
        candidate = path;
    }
    return ec ? fs::path{} : candidate;
}

bool PrivateRomOnly() {
    return FileExists(ui.root / L"preparation/private-rom-only");
}

bool HasAsset(int index) {
    if (PrivateRomOnly() && (index == 1 || index == 2)) return true;
    return FileExists(ui.root / kAssets[index].destination) ||
           (index == 3 && FileExists(ui.root / L"preparation" / kAssets[index].destination)) ||
           (index == 0 && (HasLegacyRom() || FileExists(ui.dropped_rom)));
}

bool Spawn(const fs::path& program, std::wstring command, const fs::path& cwd,
            STARTUPINFOW& startup, PROCESS_INFORMATION& process, bool inherit = false) {
    return CreateProcessW(program.c_str(), command.data(), nullptr, nullptr, inherit,
                          CREATE_NO_WINDOW, nullptr, cwd.c_str(), &startup, &process);
}

std::wstring CompileJobName(DWORD pid) {
    return L"Local\\BOF1R.Compile." + std::to_wstring(pid);
}

void BuildMarker(const char* text) {
    DWORD ignored{};
    WriteFile(GetStdHandle(STD_OUTPUT_HANDLE), text, static_cast<DWORD>(std::strlen(text)), &ignored, nullptr);
}

// Run only the native compilation in the job. The PowerShell setup, updater
// and launched game are not its members and are never killed by Cancel.
int RunCompileJob(const wchar_t* arguments) {
    wchar_t* command{};
    const auto owner_value = std::wcstoull(arguments, &command, 10);
    if (!owner_value || command == arguments || *command != L' ') return 1;
    while (*command == L' ') ++command;
    if (!*command) return 1;
    DWORD owner_pid{};
    GetWindowThreadProcessId(reinterpret_cast<HWND>(static_cast<std::uintptr_t>(owner_value)), &owner_pid);
    if (!owner_pid) return 1;
    const HANDLE job = OpenJobObjectW(JOB_OBJECT_ASSIGN_PROCESS, FALSE, CompileJobName(owner_pid).c_str());
    if (!job) {
        BuildMarker("Could not open the launcher compilation job.\n");
        return 1;
    }

    STARTUPINFOW startup{sizeof(startup)};
    startup.dwFlags = STARTF_USESTDHANDLES;
    startup.hStdInput = GetStdHandle(STD_INPUT_HANDLE);
    startup.hStdOutput = GetStdHandle(STD_OUTPUT_HANDLE);
    startup.hStdError = GetStdHandle(STD_ERROR_HANDLE);
    PROCESS_INFORMATION process{};
    std::wstring mutable_command(command);
    // Prefer foreground applications without taking away idle compile capacity.
    const bool started = CreateProcessW(nullptr, mutable_command.data(), nullptr, nullptr, TRUE,
        CREATE_NO_WINDOW | CREATE_SUSPENDED | BELOW_NORMAL_PRIORITY_CLASS, nullptr, nullptr, &startup, &process);
    const bool assigned = started && AssignProcessToJobObject(job, process.hProcess);
    CloseHandle(job);  // The launcher remains the sole owner of the kill-on-close handle.
    if (!assigned) {
        BuildMarker("Could not put CMake in the launcher compilation job.\n");
        if (started) {
            TerminateProcess(process.hProcess, 1);
            WaitForSingleObject(process.hProcess, INFINITE);
            CloseHandle(process.hThread);
            CloseHandle(process.hProcess);
        }
        return 1;
    }

    if (ResumeThread(process.hThread) == static_cast<DWORD>(-1)) {
        BuildMarker("Could not resume the isolated CMake process.\n");
        TerminateProcess(process.hProcess, 1);
    } else {
        BuildMarker("\n##COMPILE_ACTIVE\n");
    }
    CloseHandle(process.hThread);
    DWORD code = 1;
    if (WaitForSingleObject(process.hProcess, INFINITE) == WAIT_OBJECT_0)
        GetExitCodeProcess(process.hProcess, &code);
    CloseHandle(process.hProcess);
    BuildMarker("\n##COMPILE_INACTIVE\n");
    return static_cast<int>(code);
}

void Error(const std::wstring& message) {
    MessageBoxW(ui.handle, message.c_str(), kTitle, MB_OK | MB_ICONERROR);
}

int InstallGame(const fs::path& helper, const wchar_t* arguments) {
    unsigned long long value = 0;
    int play = 0;
    if (helper.filename() != L"BOF1R-install.exe" ||
        std::swscanf(arguments, L"--install %llu %d", &value, &play) != 2 || !value) return 1;
    HANDLE parent = reinterpret_cast<HANDLE>(static_cast<std::uintptr_t>(value));
    DWORD wait = WaitForSingleObject(parent, INFINITE);
    CloseHandle(parent);

    fs::path stage = helper.parent_path();
    fs::path root = stage.parent_path().parent_path();
    fs::path game = root / L"BOF1R.exe";
    if (wait != WAIT_OBJECT_0 ||
        !MoveFileExW((stage / L"BOF1R.exe").c_str(), game.c_str(),
                     MOVEFILE_REPLACE_EXISTING | MOVEFILE_WRITE_THROUGH)) {
        Error(L"Could not install the built game. Open BOF1R.exe again to retry.");
        return 1;
    }

    if (play) {
        STARTUPINFOW startup{sizeof(startup)};
        PROCESS_INFORMATION process{};
        if (!Spawn(game, Quote(game), root, startup, process)) {
            Error(L"The game was installed. Open BOF1R.exe to try launching it again.");
            return 1;
        }
        CloseHandle(process.hThread);
        CloseHandle(process.hProcess);
    }
    return 0;
}

// Written by the game's self-updater (src/update_check.h) after it
// swaps in a newer player package and relaunches this setup.
fs::path UpdateMarker() { return ui.root / L"LocalBuild" / L"update" / L"pending.txt"; }
bool UpdatePending() { return FileExists(UpdateMarker()); }
void ClearUpdatePending() {
    std::error_code error;
    fs::remove(UpdateMarker(), error);
}

bool ScheduleInstall(bool play) {
    fs::path helper = Stage(ui.root) / L"BOF1R-install.exe";
    if (!CopyFileW(ExePath().c_str(), helper.c_str(), FALSE)) return false;

    HANDLE parent{};
    if (!DuplicateHandle(GetCurrentProcess(), GetCurrentProcess(), GetCurrentProcess(),
                         &parent, SYNCHRONIZE, TRUE, 0)) return false;
    std::wstring command = Quote(helper) + L" --install " +
        std::to_wstring(reinterpret_cast<std::uintptr_t>(parent)) + (play ? L" 1" : L" 0");
    STARTUPINFOW startup{sizeof(startup)};
    PROCESS_INFORMATION process{};
    bool started = Spawn(helper, command, ui.root, startup, process, true);
    CloseHandle(parent);
    if (started) {
        CloseHandle(process.hThread);
        CloseHandle(process.hProcess);
    }
    return started;
}

void Post(UINT message, WPARAM value, std::wstring status) {
    auto text = std::make_unique<std::wstring>(std::move(status));
    if (PostMessageW(ui.handle, message, value, reinterpret_cast<LPARAM>(text.get()))) text.release();
}

void Build(const fs::path& root, const fs::path& rom) {
    std::ofstream log(root / L"LocalBuild" / L"setup.log", std::ios::binary);
    if (!log) {
        Post(kFinished, false, L"Could not write LocalBuild\\setup.log.");
        return;
    }

    SECURITY_ATTRIBUTES inherit{sizeof(inherit), nullptr, TRUE};
    HANDLE read{}, write{};
    if (!CreatePipe(&read, &write, &inherit, 0)) {
        Post(kFinished, false, L"Could not read build output.");
        return;
    }
    HANDLE input = CreateFileW(L"NUL", GENERIC_READ, FILE_SHARE_READ | FILE_SHARE_WRITE,
                               &inherit, OPEN_EXISTING, FILE_ATTRIBUTE_NORMAL, nullptr);
    bool pipeReady = SetHandleInformation(read, HANDLE_FLAG_INHERIT, 0);
    STARTUPINFOW startup{sizeof(startup)};
    startup.dwFlags = STARTF_USESTDHANDLES;
    startup.hStdInput = input;
    startup.hStdOutput = startup.hStdError = write;
    PROCESS_INFORMATION process{};
    wchar_t system[MAX_PATH]{};
    UINT systemLength = GetSystemDirectoryW(system, MAX_PATH);
    fs::path shell = fs::path(system) / L"WindowsPowerShell/v1.0/powershell.exe";
    bool started = pipeReady && input != INVALID_HANDLE_VALUE && systemLength && systemLength < MAX_PATH &&
        Spawn(shell, Quote(shell) + L" -NoProfile -NonInteractive -ExecutionPolicy Bypass -File " +
              Quote(root / L"start_bof1r_recomp.ps1") +
              (ui.omni ? L" -OmniLaunch -OmniOwner " +
                             std::to_wstring(reinterpret_cast<std::uintptr_t>(ui.handle)) + ui.omni_arguments :
                         L" -StageBootstrap" + (rom.empty() ? std::wstring{} : L" -RomPath " + Quote(rom))),
              root, startup, process, true);
    CloseHandle(write);
    if (input != INVALID_HANDLE_VALUE) CloseHandle(input);
    if (!started) {
        CloseHandle(read);
        Post(kFinished, false, L"Could not start Windows PowerShell.");
        return;
    }
    CloseHandle(process.hThread);

    int low = 0, high = 0, progress = 0;
    std::string pending, line;
    char buffer[4096];
    bool shell_exited = false;
    DWORD final_output = 0;
    for (;;) {
        const bool just_exited = !shell_exited && WaitForSingleObject(process.hProcess, 0) == WAIT_OBJECT_0;
        DWORD available{};
        if (!PeekNamedPipe(read, nullptr, 0, nullptr, &available, nullptr)) break;
        if (just_exited) {
            shell_exited = true;
            final_output = available;
        }
        if (shell_exited) available = std::min(available, final_output);
        if (!available) {
            if (shell_exited) break;
            // A launched game can keep an inherited pipe open after PowerShell exits.
            if (WaitForSingleObject(process.hProcess, 50) == WAIT_FAILED) break;
            continue;
        }
        DWORD got{};
        if (!ReadFile(read, buffer, std::min(available, static_cast<DWORD>(sizeof(buffer))), &got, nullptr) || !got) break;
        if (shell_exited) final_output -= got;
        log.write(buffer, got);
        log.flush();
        pending.append(buffer, got);
        std::size_t newline;
        while ((newline = pending.find('\n')) != std::string::npos) {
            line = pending.substr(0, newline);
            pending.erase(0, newline + 1);
            if (!line.empty() && line.back() == '\r') line.pop_back();
            if (line == "##COMPILE_ACTIVE" || line == "##COMPILE_INACTIVE") {
                PostMessageW(ui.handle, kCompiling, line == "##COMPILE_ACTIVE", 0);
                continue;
            }
            char label[128]{};
            int first = 0, last = 0;
            int step = 0, total = 0;
            if (std::sscanf(line.c_str(), "##PHASE %d-%d %127[^\n]", &first, &last, label) == 3) {
                low = first;
                high = last;
            } else if (std::sscanf(line.c_str(), "##PHASE %d %127[^\n]", &first, label) == 2) {
                high = low = first;
            } else if (std::sscanf(line.c_str(), "[%d/%d]", &step, &total) == 2 &&
                       total > 0 && step >= 0 && step <= total && high > low) {
                first = low + static_cast<int>((high - low) *
                    (static_cast<long long>(step)) / total);
            } else {
                continue;
            }
            int next = std::clamp(first, 0, 99);
            if (next > progress || label[0]) {
                progress = std::max(progress, next);
                Post(kProgress, progress, std::wstring(label, label + std::strlen(label)));
            }
        }
    }
    CloseHandle(read);
    DWORD code = 1;
    if (WaitForSingleObject(process.hProcess, INFINITE) == WAIT_OBJECT_0)
        GetExitCodeProcess(process.hProcess, &code);
    CloseHandle(process.hProcess);
    if (code == ERROR_CANCELLED) {
        log << "\nBuild canceled.\n";
        Post(kFinished, Cancelled, L"Build canceled. Retry when you’re ready.");
        return;
    }
    bool success = code == 0 && (ui.omni || (FileExists(Stage(root) / L"BOF1R.exe") &&
                    FileExists(root / L"SDL2.dll")));
    Post(kFinished, success ? Succeeded : Failed, success ? L"The game is ready to install." :
         L"Setup failed. See LocalBuild\\setup.log, then retry.");
}

int Scale(int value) { return MulDiv(value, ui.dpi, 96); }

void SetProgress(int value) {
    ui.progress = value;
    SetWindowTextW(ui.percent, (std::to_wstring(value) + L"%").c_str());
    InvalidateRect(ui.bar, nullptr, FALSE);
}

void ShowCompileElapsed() {
    const auto seconds = (GetTickCount64() - ui.compile_started) / 1000;
    std::wstring status = L"Building the game... ";
    if (seconds >= 60) {
        status += std::to_wstring(seconds / 60) + L"m ";
        if (seconds % 60 < 10) status += L"0";
    }
    status += std::to_wstring(seconds % 60) + L"s elapsed";
    SetWindowTextW(ui.status, status.c_str());
}

void RefreshInputs() {
    int found = 0;
    for (int i = 0; i < kAssetCount; ++i) found += HasAsset(i) ? 1 : 0;
    SetWindowTextW(ui.percent, (std::to_wstring(found) + L" / " + std::to_wstring(kAssetCount)).c_str());
    SetWindowTextW(ui.status, found == kAssetCount ? L"Files ready. Build the game on this PC."
        : L"Choose the missing game and setup files.");
    SetWindowTextW(ui.action, found == kAssetCount ? L"Build game" : L"Choose files...");
}

void PickMissingFiles() {
    for (int i = 0; i < kAssetCount; ++i) {
        if (HasAsset(i)) continue;
        wchar_t path[32768]{};
        OPENFILENAMEW dialog{sizeof(dialog)};
        dialog.hwndOwner = ui.handle;
        dialog.lpstrTitle = kAssets[i].picker;
        const auto initial = ui.root / L"game";
        if (i == 0 && RealDirectory(initial)) dialog.lpstrInitialDir = initial.c_str();
        dialog.lpstrFilter = kAssets[i].filter;
        dialog.lpstrFile = path;
        dialog.nMaxFile = static_cast<DWORD>(std::size(path));
        dialog.Flags = OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST | OFN_NOCHANGEDIR;
        if (!GetOpenFileNameW(&dialog)) {
            if (CommDlgExtendedError()) Error(L"Could not open the file picker.");
            return;
        }
        fs::path source(path);
        if (i == 0 && PrivateRomOnly()) {
            const auto ext = source.extension().native();
            if (!FileExists(source) || (_wcsicmp(ext.c_str(), L".gba") != 0 &&
                                        _wcsicmp(ext.c_str(), L".zip") != 0)) {
                Error(L"Select a .gba ROM or a .zip archive.");
                return;
            }
            ui.dropped_rom = source;
            RefreshInputs();
            continue;
        }
        fs::path target = ui.root / kAssets[i].destination;
        if (i == 0 && _wcsicmp(source.extension().c_str(), L".gba") == 0) {
            target = ui.root / L"Breath of Fire (USA).gba";
        }
        if (!CopyFileW(source.c_str(), target.c_str(), TRUE)) {
            Error(L"Could not copy the selected file to:\n" + target.native());
            return;
        }
        RefreshInputs();
    }
}

void CancelCompile(bool close_after_cancel) {
    if (!ui.compiling || ui.cancelling) return;
    if (!TerminateJobObject(ui.build_job, ERROR_CANCELLED)) {
        Error(L"Could not cancel the build. Setup will keep running.");
        return;
    }
    ui.cancelling = true;
    ui.close_after_cancel = close_after_cancel;
    KillTimer(ui.handle, kCompileTimer);
    EnableWindow(ui.action, FALSE);
    SetWindowTextW(ui.status, L"Stopping the build...");
}

void OnAction() {
    if (ui.building) {
        CancelCompile(false);
        return;
    }
    if (ui.ready) {
        if (ScheduleInstall(true)) DestroyWindow(ui.handle);
        else Error(L"Could not start the installer. The setup executable is still available.");
        return;
    }
    for (int i = 0; !ui.omni && i < kAssetCount; ++i) {
        if (!HasAsset(i)) {
            PickMissingFiles();
            RefreshInputs();
            if (PrivateRomOnly() && HasAsset(i)) continue;
            return;
        }
    }
    if (!FileExists(ui.root / L"start_bof1r_recomp.ps1")) {
        Error(L"Place BOF1R.exe in the project folder beside start_bof1r_recomp.ps1.");
        return;
    }
    std::error_code error;
    fs::create_directories(ui.root / L"LocalBuild", error);
    if (error) {
        Error(L"Could not create LocalBuild. Check permissions for this project folder.");
        return;
    }
    if (ui.omni) {
        SetLastError(ERROR_SUCCESS);
        ui.build_job = CreateJobObjectW(nullptr, CompileJobName(GetCurrentProcessId()).c_str());
        const DWORD job_error = GetLastError();
        JOBOBJECT_EXTENDED_LIMIT_INFORMATION limits{};
        limits.BasicLimitInformation.LimitFlags = JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE;
        if (!ui.build_job || job_error == ERROR_ALREADY_EXISTS ||
            !SetInformationJobObject(ui.build_job, JobObjectExtendedLimitInformation, &limits, sizeof(limits))) {
            if (ui.build_job) CloseHandle(ui.build_job);
            ui.build_job = nullptr;
            Error(L"Could not reserve a safe compilation job.");
            return;
        }
    }
    SetWindowTextW(ui.caption, L"Installing...");
    SetWindowTextW(ui.status, L"Verifying game files and preparing the build...");
    EnableWindow(ui.action, FALSE);
    ShowWindow(ui.action, SW_HIDE);
    SetProgress(0);
    ui.building = true;
    std::thread(Build, ui.root, ui.omni || HasLegacyRom() ? fs::path{} : ui.dropped_rom).detach();
}

void Fill(HDC dc, const RECT& area, COLORREF color) {
    HBRUSH brush = CreateSolidBrush(color);
    FillRect(dc, &area, brush);
    DeleteObject(brush);
}

LRESULT CALLBACK WindowProc(HWND window, UINT message, WPARAM wp, LPARAM lp) {
    switch (message) {
        case WM_CTLCOLORSTATIC: {
            HDC dc = reinterpret_cast<HDC>(wp);
            HWND item = reinterpret_cast<HWND>(lp);
            SetBkMode(dc, TRANSPARENT);
            SetTextColor(dc, item == ui.title ? kGold : item == ui.status ? kMuted : kCream);
            return reinterpret_cast<LRESULT>(ui.background);
        }
        case WM_DRAWITEM: {
            auto& item = *reinterpret_cast<DRAWITEMSTRUCT*>(lp);
            RECT area = item.rcItem;
            Fill(item.hDC, area, kBorder);
            InflateRect(&area, -Scale(1), -Scale(1));
            if (item.CtlID == kBar) {
                Fill(item.hDC, area, kTrack);
                InflateRect(&area, -Scale(3), -Scale(3));
                area.right = area.left + MulDiv(area.right - area.left, ui.progress, 100);
                Fill(item.hDC, area, kEmber);
            } else if (item.CtlID == kAction) {
                Fill(item.hDC, area, item.itemState & ODS_SELECTED ? kGold : kEmber);
                wchar_t text[48]{};
                GetWindowTextW(item.hwndItem, text, static_cast<int>(std::size(text)));
                HGDIOBJ previous = SelectObject(item.hDC, ui.normal);
                SetBkMode(item.hDC, TRANSPARENT);
                SetTextColor(item.hDC, kBackground);
                DrawTextW(item.hDC, text, -1, &area, DT_SINGLELINE | DT_CENTER | DT_VCENTER);
                SelectObject(item.hDC, previous);
                if (item.itemState & ODS_FOCUS) {
                    InflateRect(&area, -Scale(3), -Scale(3));
                    DrawFocusRect(item.hDC, &area);
                }
            }
            return TRUE;
        }
        case DM_GETDEFID:
            return MAKELONG(kAction, DC_HASDEFID);
        case WM_COMMAND:
            if (LOWORD(wp) == kAction && HIWORD(wp) == BN_CLICKED) OnAction();
            return 0;
        case WM_TIMER:
            if (wp != kCompileTimer) break;
            if (ui.compiling && !ui.cancelling) ShowCompileElapsed();
            return 0;
        case kProgress: {
            std::unique_ptr<std::wstring> status(reinterpret_cast<std::wstring*>(lp));
            if (ui.cancelling) return 0;
            SetProgress(static_cast<int>(wp));
            if (!ui.compiling && !status->empty()) SetWindowTextW(ui.status, status->c_str());
            return 0;
        }
        case kCompiling:
            ui.compiling = wp && ui.build_job;
            if (ui.compiling && !ui.cancelling) {
                ui.compile_started = GetTickCount64();
                ShowCompileElapsed();
                SetTimer(window, kCompileTimer, 1000, nullptr);
                SetWindowTextW(ui.action, L"Cancel build");
                ShowWindow(ui.action, SW_SHOW);
                EnableWindow(ui.action, TRUE);
                SetFocus(ui.action);
            } else {
                KillTimer(window, kCompileTimer);
                EnableWindow(ui.action, FALSE);
                ShowWindow(ui.action, SW_HIDE);
            }
            return 0;
        case kFinished: {
            std::unique_ptr<std::wstring> status(reinterpret_cast<std::wstring*>(lp));
            KillTimer(window, kCompileTimer);
            if (ui.build_job) CloseHandle(ui.build_job);
            ui.build_job = nullptr;
            ui.compiling = ui.cancelling = false;
            ui.building = false;
            ui.ready = wp == Succeeded;
            if (wp == Cancelled && ui.close_after_cancel) {
                DestroyWindow(window);
                return 0;
            }
            ui.close_after_cancel = false;
            if (ui.omni && ui.ready) {
                DestroyWindow(window);
                return 0;
            }
            if (ui.ready) SetProgress(100);
            SetWindowTextW(ui.caption, ui.ready ? L"Setup complete" :
                wp == Cancelled ? L"Build canceled" : L"Setup interrupted");
            SetWindowTextW(ui.status, status->c_str());
            SetWindowTextW(ui.action, ui.ready ? L"Install & play" : L"Retry");
            ShowWindow(ui.action, SW_SHOW);
            EnableWindow(ui.action, TRUE);
            SetFocus(ui.action);
            if (wp != Cancelled && UpdatePending()) {
                ClearUpdatePending();
                if (ui.ready && ScheduleInstall(true)) DestroyWindow(ui.handle);
            }
            return 0;
        }
        case WM_CLOSE:
            if (ui.building) {
                if (ui.compiling && !ui.cancelling) CancelCompile(true);
                else if (ui.cancelling) ui.close_after_cancel = true;
                else SetWindowTextW(ui.status, L"Setup is preparing or finalizing files.");
            } else if (!ui.ready || ScheduleInstall(false)) {
                DestroyWindow(window);
            } else {
                Error(L"Could not start the installer. Use Install & play to retry.");
            }
            return 0;
        case WM_DESTROY:
            PostQuitMessage(0);
            return 0;
    }
    return DefWindowProcW(window, message, wp, lp);
}

}  // namespace

int WINAPI wWinMain(HINSTANCE instance, HINSTANCE, PWSTR arguments, int show) {
    constexpr wchar_t compile_job[] = L"--compile-job ";
    if (std::wcsncmp(arguments, compile_job, std::size(compile_job) - 1) == 0)
        return RunCompileJob(arguments + std::size(compile_job) - 1);
    fs::path executable = ExePath();
    if (std::wcsncmp(arguments, L"--install ", 10) == 0) return InstallGame(executable, arguments);
    if (executable.empty()) return 1;
    if (_wcsicmp(executable.filename().c_str(), L"BOF1R.exe") != 0) {
        Error(L"Name the setup executable BOF1R.exe and place it in the project folder.");
        return 1;
    }
    ui.root = executable.parent_path();
    ui.omni = FileExists(ui.root / L"scripts/omni-catalog.py");
    if (!ui.omni && FileExists(ui.root / L"VERSION")) {
        Error(L"Incomplete release. Extract the entire ZIP and try again.");
        return 1;
    }
    if (ui.omni) {
        int count = 0;
        LPWSTR* items = CommandLineToArgvW(GetCommandLineW(), &count);
        if (!items) return 1;
        for (int i = 1; i < count; ++i) {
            const std::wstring item = items[i];
            if (item == L"--check-update") {
                ui.omni_arguments += L" -CheckUpdate";
                continue;
            }
            const wchar_t* key = item == L"--region" ? L" -Region " : item == L"--language" ?
                L" -Language " : item == L"--rom" ? L" -RomPath " : nullptr;
            if (!key || i + 1 == count || std::wcschr(items[i + 1], L'"')) {
                LocalFree(items);
                Error(L"Use --region usa|eu|jp, --language en|fr|de|ja, or --rom PATH.");
                return 1;
            }
            ++i;
            const std::wstring token = items[i];
            if ((item == L"--region" && token != L"usa" && token != L"eu" && token != L"jp") ||
                (item == L"--language" && token != L"en" && token != L"fr" && token != L"de" && token != L"ja")) {
                LocalFree(items);
                Error(L"Use --region usa|eu|jp or --language en|fr|de|ja.");
                return 1;
            }
            auto value = fs::path(items[i]);
            if (item == L"--rom") {
                std::error_code error;
                value = fs::absolute(value, error);
                if (error || !FileExists(value)) {
                    LocalFree(items);
                    Error(L"Selected ROM file is missing.");
                    return 1;
                }
            }
            ui.omni_arguments += key + Quote(value);
        }
        LocalFree(items);
    }
    if (!ui.omni && PrivateRomOnly()) {
        for (const wchar_t* asset : {L"open-gba-bios.bin", L"open_bios.reference.toml",
                                     L"Breath of Fire Improved 2.2.ips",
                                     L"gbarecomp-cli-windows-x86_64.zip"}) {
            if (!FileExists(ui.root / L"preparation" / asset)) {
                Error(L"Incomplete private ROM-only package. Extract the entire ZIP again.");
                return 1;
            }
        }
    }
    HANDLE instanceLock = CreateMutexW(nullptr, FALSE, L"Local\\BOF1R.FirstTimeSetup");
    DWORD lockStatus = GetLastError();
    if (!instanceLock || lockStatus == ERROR_ALREADY_EXISTS) {
        if (instanceLock) CloseHandle(instanceLock);
        Error(L"Setup is already open or could not reserve the build.");
        return 1;
    }

    SetProcessDPIAware();
    HDC screen = GetDC(nullptr);
    ui.dpi = GetDeviceCaps(screen, LOGPIXELSX);
    ReleaseDC(nullptr, screen);
    ui.background = CreateSolidBrush(kBackground);
    constexpr wchar_t kClass[] = L"BOF1RSetup";
    WNDCLASSW wc{};
    wc.lpfnWndProc = WindowProc;
    wc.hInstance = instance;
    wc.hbrBackground = ui.background;
    wc.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));
    wc.lpszClassName = kClass;
    if (!RegisterClassW(&wc)) return 1;

    constexpr DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU;
    RECT size{0, 0, Scale(620), Scale(220)}, work{};
    AdjustWindowRectEx(&size, style, FALSE, 0);
    SystemParametersInfoW(SPI_GETWORKAREA, 0, &work, 0);
    int width = size.right - size.left, height = size.bottom - size.top;
    ui.handle = CreateWindowExW(WS_EX_CONTROLPARENT, kClass, kTitle, style,
        work.left + (work.right - work.left - width) / 2,
        work.top + (work.bottom - work.top - height) / 2,
        width, height, nullptr, nullptr, instance, nullptr);
    if (!ui.handle) return 1;

    auto font = [](int points, int weight) {
        return CreateFontW(-MulDiv(points, ui.dpi, 72), 0, 0, 0, weight, FALSE, FALSE, FALSE,
            DEFAULT_CHARSET, OUT_DEFAULT_PRECIS, CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY,
            DEFAULT_PITCH, L"Segoe UI");
    };
    ui.normal = font(10, FW_NORMAL);
    ui.heading = font(16, FW_NORMAL);
    ui.brand = font(11, FW_BOLD);
    auto control = [&](const wchar_t* type, const wchar_t* text, DWORD flags, HFONT f,
                       int x, int y, int w, int h, int id = 0) {
        HWND item = CreateWindowExW(0, type, text, WS_CHILD | WS_VISIBLE | flags,
            Scale(x), Scale(y), Scale(w), Scale(h), ui.handle,
            reinterpret_cast<HMENU>(static_cast<INT_PTR>(id)), instance, nullptr);
        SendMessageW(item, WM_SETFONT, reinterpret_cast<WPARAM>(f), FALSE);
        return item;
    };
    ui.title = control(L"STATIC", kTitle, 0, ui.brand, 30, 24, 560, 26);
    ui.caption = control(L"STATIC", L"First-time setup", 0, ui.heading, 30, 78, 420, 32);
    ui.percent = control(L"STATIC", L"", SS_RIGHT, ui.heading, 476, 78, 114, 32);
    ui.bar = control(L"STATIC", L"Installation progress", SS_OWNERDRAW, ui.normal, 30, 120, 560, 30, kBar);
    ui.status = control(L"STATIC", L"", 0, ui.normal, 30, 163, 400, 44, kStatus);
    ui.action = control(L"BUTTON", L"", BS_OWNERDRAW | WS_TABSTOP, ui.normal, 450, 163, 140, 34, kAction);
    std::error_code game_folder_error;
    fs::create_directory(ui.root / L"game", game_folder_error);
    if (!ui.omni && !HasLegacyRom()) ui.dropped_rom = FindDroppedRom();
    RefreshInputs();
    ShowWindow(ui.handle, show);
    SetFocus(ui.action);
    // Post-update relaunch: every input is already in place, so start
    // the rebuild immediately instead of waiting for the Build click.
    const bool pending = UpdatePending();
    if (ui.omni || PrivateRomOnly() || pending || !ui.dropped_rom.empty()) {
        bool all = true;
        for (int i = 0; i < kAssetCount; ++i) all = all && HasAsset(i);
        if (ui.omni || all || PrivateRomOnly()) {
            PostMessageW(ui.handle, WM_COMMAND, MAKEWPARAM(kAction, BN_CLICKED), 0);
        } else if (pending) {
            ClearUpdatePending();
        }
    }

    MSG message{};
    while (GetMessageW(&message, nullptr, 0, 0) > 0) {
        if (!IsDialogMessageW(ui.handle, &message)) {
            TranslateMessage(&message);
            DispatchMessageW(&message);
        }
    }
    DeleteObject(ui.normal);
    DeleteObject(ui.heading);
    DeleteObject(ui.brand);
    DeleteObject(ui.background);
    CloseHandle(instanceLock);
    return 0;
}
