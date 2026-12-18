#include "player.h"
#include <atomic>
#include <chrono>
#include <thread>
#include <unordered_set>
#define NOMINMAX
#include <windows.h>

// Depends on the Win32 types above.
#include <commdlg.h>
namespace slim {
std::string bin() { return "BOF1R.exe"; }
fs::path exe() {
  std::vector<wchar_t> b(32768);
  auto n = GetModuleFileNameW(nullptr, b.data(), DWORD(b.size()));
  if (!n || n >= b.size())
    fail("Cannot find program");
  return fs::canonical(fs::path(b.data(), b.data() + n));
}
void env(const char *n, const std::string &v) {
  auto key = fs::u8path(n).native(), value = fs::u8path(v).native();
  _wputenv_s(key.c_str(), value.c_str());
  SetEnvironmentVariableW(key.c_str(), value.c_str());
}
fs::path pick() {
  std::vector<wchar_t> b(32768);
  OPENFILENAMEW o{sizeof(o)};
  o.lpstrFilter = L"GBA ROM or ZIP\0*.gba;*.zip\0All files\0*.*\0";
  o.lpstrFile = b.data();
  o.nMaxFile = DWORD(b.size());
  o.lpstrTitle = L"Choose your clean USA Breath of Fire ROM";
  o.Flags = OFN_FILEMUSTEXIST | OFN_PATHMUSTEXIST | OFN_NOCHANGEDIR;
  return GetOpenFileNameW(&o) ? fs::path(b.data()) : fs::path{};
}
void info(const std::string &s, bool error) {
  MessageBoxW(nullptr, fs::u8path(s).c_str(), L"Breath of Fire Recomp",
              MB_OK | (error ? MB_ICONERROR : MB_ICONINFORMATION));
}

namespace {
// Launcher look follows the in-game Recomp Menu (bof1r_recomp_menu.h):
// opaque dark panel, gold frame, centered title, white text, full-width
// gold highlight. The menu decodes its colours from the ROM at runtime;
// these constants approximate that palette without copying any ROM asset.
constexpr COLORREF kBg = RGB(0x0B, 0x10, 0x26);
constexpr COLORREF kPanel = RGB(0x16, 0x20, 0x5A);
constexpr COLORREF kHighlight = RGB(0x2A, 0x3A, 0x7A);
constexpr COLORREF kGold = RGB(0xC9, 0xA2, 0x27);
constexpr COLORREF kGoldDark = RGB(0x8A, 0x6D, 0x1F);
constexpr COLORREF kGoldPale = RGB(0xFF, 0xF3, 0xB0);
constexpr COLORREF kText = RGB(0xFF, 0xFF, 0xFF);
constexpr COLORREF kMuted = RGB(0xB9, 0xC2, 0xE8);
constexpr COLORREF kError = RGB(0xFF, 0xB0, 0xA0);
constexpr COLORREF kInset = RGB(0x05, 0x08, 0x1A);
enum { ID_BROWSE = 101, ID_LAUNCH, ID_QUIT, ID_PATH, ID_BAR, ID_STATUS };

struct LauncherState {
  fs::path rom;
  LauncherHooks hooks;
  HWND window = nullptr, path_box = nullptr, status = nullptr, bar = nullptr;
  HWND browse = nullptr, launch_btn = nullptr, quit_btn = nullptr;
  HFONT title_font = nullptr, body_font = nullptr, bold_font = nullptr;
  HFONT small_font = nullptr, mono_font = nullptr;
  HBRUSH bg_brush = nullptr;
  bool busy = false, error = false;
  int pct = 0;
  std::optional<int> exit_code; // Set once the game has run and exited.
  std::string fatal;            // Game error after its window appeared.
};

std::wstring wide(const std::string &s) { return fs::u8path(s).wstring(); }

void set_status(LauncherState &s, const std::string &text, bool error,
                int pct) {
  s.error = error;
  if (pct >= 0)
    s.pct = pct;
  SetWindowTextW(s.status, wide(text).c_str());
  InvalidateRect(s.status, nullptr, TRUE);
  InvalidateRect(s.bar, nullptr, TRUE);
  UpdateWindow(s.window);
}

void pump() {
  MSG m;
  while (PeekMessageW(&m, nullptr, 0, 0, PM_REMOVE)) {
    TranslateMessage(&m);
    DispatchMessageW(&m);
  }
}

void frame(HDC dc, RECT r, COLORREF color, int width) {
  HBRUSH brush = CreateSolidBrush(color);
  for (int i = 0; i < width; i++) {
    FrameRect(dc, &r, brush);
    InflateRect(&r, -1, -1);
  }
  DeleteObject(brush);
}

void fill(HDC dc, RECT r, COLORREF color) {
  HBRUSH brush = CreateSolidBrush(color);
  FillRect(dc, &r, brush);
  DeleteObject(brush);
}

void draw_item(LauncherState &s, const DRAWITEMSTRUCT &d) {
  RECT r = d.rcItem;
  if (d.CtlID == ID_PATH) {
    fill(d.hDC, r, kInset);
    frame(d.hDC, r, kGoldDark, 2);
    InflateRect(&r, -12, 0);
    SetBkMode(d.hDC, TRANSPARENT);
    SelectObject(d.hDC, s.mono_font);
    const bool empty = s.rom.empty();
    SetTextColor(d.hDC, empty ? kMuted : kText);
    std::wstring text =
        empty ? L"No ROM chosen yet" : s.rom.wstring();
    DrawTextW(d.hDC, text.c_str(), -1, &r,
              DT_SINGLELINE | DT_VCENTER | DT_PATH_ELLIPSIS);
    return;
  }
  if (d.CtlID == ID_BAR) {
    fill(d.hDC, r, kInset);
    RECT inner = r;
    InflateRect(&inner, -2, -2);
    const int w = (inner.right - inner.left) * s.pct / 100;
    RECT done = inner;
    done.right = inner.left + w;
    fill(d.hDC, done, kGold);
    // Segment stripes, like tiled menu art.
    for (int x = inner.left + 14; x < done.right; x += 16) {
      RECT stripe{x, inner.top, x + 2, inner.bottom};
      fill(d.hDC, stripe, kGoldDark);
    }
    frame(d.hDC, r, kGoldDark, 2);
    return;
  }
  // Buttons.
  const bool disabled = (d.itemState & ODS_DISABLED) != 0;
  const bool pressed = (d.itemState & ODS_SELECTED) != 0;
  fill(d.hDC, r, d.CtlID == ID_LAUNCH ? kHighlight : kPanel);
  frame(d.hDC, r, disabled ? kGoldDark : kGold, 2);
  if (d.CtlID == ID_LAUNCH && !disabled) {
    RECT inner = r;
    InflateRect(&inner, -4, -4);
    frame(d.hDC, inner, kGoldPale, 1);
  }
  if (pressed)
    OffsetRect(&r, 1, 1);
  wchar_t text[64]{};
  GetWindowTextW(d.hwndItem, text, 64);
  SetBkMode(d.hDC, TRANSPARENT);
  SelectObject(d.hDC, s.bold_font);
  SetTextColor(d.hDC, disabled ? kMuted : kText);
  DrawTextW(d.hDC, text, -1, &r, DT_SINGLELINE | DT_CENTER | DT_VCENTER);
}

void set_busy(LauncherState &s, bool busy) {
  s.busy = busy;
  EnableWindow(s.browse, !busy);
  EnableWindow(s.launch_btn, !busy);
  EnableWindow(s.quit_btn, !busy);
}

void on_browse(LauncherState &s) {
  auto p = pick();
  if (p.empty())
    return;
  s.rom = p;
  InvalidateRect(s.path_box, nullptr, TRUE);
  std::string problem = s.hooks.check ? s.hooks.check(p) : "";
  if (problem.empty())
    set_status(s, "ROM verified. Press Launch to play.", false, 0);
  else
    set_status(s, problem, true, 0);
}

// The game window is created (possibly hidden, revealed at title) by
// engine code we do not touch, so the launcher watches for it instead:
// any new visible top-level window of this process counts as it popping
// up. Windows that already existed before the run are ignored.
struct WindowScan {
  HWND launcher;
  DWORD pid;
  const std::unordered_set<HWND> *before = nullptr; // Null: collect.
  std::unordered_set<HWND> found;
};

BOOL CALLBACK scan_window(HWND hwnd, LPARAM lp) {
  auto &scan = *reinterpret_cast<WindowScan *>(lp);
  DWORD pid = 0;
  GetWindowThreadProcessId(hwnd, &pid);
  if (hwnd == scan.launcher || pid != scan.pid || !IsWindowVisible(hwnd))
    return TRUE;
  if (!scan.before) {
    scan.found.insert(hwnd);
    return TRUE;
  }
  if (scan.before->count(hwnd) || GetWindow(hwnd, GW_OWNER) ||
      GetWindowTextLengthW(hwnd) == 0)
    return TRUE;
  RECT rect;
  if (!GetWindowRect(hwnd, &rect) || rect.right <= rect.left ||
      rect.bottom <= rect.top)
    return TRUE;
  scan.found.insert(hwnd);
  return FALSE; // One is enough.
}

void on_launch(LauncherState &s) {
  if (s.busy)
    return;
  if (s.rom.empty()) {
    set_status(s, "Choose your clean USA ROM first.", true, 0);
    on_browse(s);
    return;
  }
  set_busy(s, true);
  try {
    s.hooks.launch(s.rom, [&s](int pct, const std::string &text) {
      set_status(s, text, false, pct);
      pump();
    });
  } catch (const std::exception &e) {
    set_busy(s, false);
    set_status(s, e.what(), true, 0);
    return;
  }
  if (!s.hooks.run) {
    s.exit_code = 0;
    DestroyWindow(s.window);
    return;
  }
  // Prepared. Keep the launcher up with "Launching..." (buttons stay
  // disabled) while the game starts on this thread, exactly as it ran
  // before; a watcher hides the launcher only once the game window is
  // actually visible. ShowWindowAsync never blocks the watcher on this
  // thread's message pump, so joining it below cannot deadlock.
  set_status(s, "Launching...", false, 100);
  pump();
  WindowScan scan{s.window, GetCurrentProcessId(), nullptr, {}};
  EnumWindows(scan_window, reinterpret_cast<LPARAM>(&scan));
  const auto before = scan.found;
  std::atomic<bool> stop{false}, window_up{false};
  std::thread watcher([&] {
    while (!stop) {
      WindowScan check{s.window, GetCurrentProcessId(), &before, {}};
      EnumWindows(scan_window, reinterpret_cast<LPARAM>(&check));
      if (!check.found.empty()) {
        window_up = true;
        ShowWindowAsync(s.window, SW_HIDE);
        return;
      }
      std::this_thread::sleep_for(std::chrono::milliseconds(50));
    }
  });
  int code = 0;
  std::string problem;
  try {
    code = s.hooks.run();
  } catch (const std::exception &e) {
    problem = e.what();
  }
  stop = true;
  watcher.join();
  if (window_up) {
    // The game window popped up; the launcher's job is done. A later
    // game error is reported by the caller, not by reviving it.
    if (!problem.empty())
      s.fatal = problem;
    else
      s.exit_code = code;
    DestroyWindow(s.window);
    return;
  }
  // The game never opened its window: back to the launcher to retry.
  ShowWindow(s.window, SW_SHOW);
  SetForegroundWindow(s.window);
  set_busy(s, false);
  set_status(s,
             problem.empty()
                 ? "The game closed before its window opened" +
                       (code ? " (exit code " + std::to_string(code) + ")"
                             : "") +
                       ". Press Launch to try again."
                 : problem,
             true, 0);
}

LRESULT CALLBACK launcher_proc(HWND window, UINT msg, WPARAM wp, LPARAM lp) {
  auto *s = reinterpret_cast<LauncherState *>(
      GetWindowLongPtrW(window, GWLP_USERDATA));
  switch (msg) {
  case WM_CREATE: {
    auto *create = reinterpret_cast<CREATESTRUCTW *>(lp);
    s = static_cast<LauncherState *>(create->lpCreateParams);
    SetWindowLongPtrW(window, GWLP_USERDATA,
                      reinterpret_cast<LONG_PTR>(s));
    s->window = window;
    auto font = [](int size, bool bold, const wchar_t *face) {
      return CreateFontW(-size, 0, 0, 0, bold ? FW_BOLD : FW_NORMAL, FALSE,
                         FALSE, FALSE, DEFAULT_CHARSET, OUT_DEFAULT_PRECIS,
                         CLIP_DEFAULT_PRECIS, CLEARTYPE_QUALITY,
                         DEFAULT_PITCH | FF_DONTCARE, face);
    };
    s->title_font = font(30, true, L"Segoe UI");
    s->body_font = font(17, false, L"Segoe UI");
    s->bold_font = font(18, true, L"Segoe UI");
    s->small_font = font(13, false, L"Segoe UI");
    s->mono_font = font(15, false, L"Consolas");
    s->bg_brush = CreateSolidBrush(kBg);
    auto child = [&](const wchar_t *cls, const wchar_t *text, DWORD style,
                     int x, int y, int w, int h, int id, HFONT f) {
      HWND c = CreateWindowExW(0, cls, text, WS_CHILD | WS_VISIBLE | style,
                               x, y, w, h, window,
                               reinterpret_cast<HMENU>(INT_PTR(id)), nullptr,
                               nullptr);
      SendMessageW(c, WM_SETFONT, reinterpret_cast<WPARAM>(f), TRUE);
      return c;
    };
    child(L"STATIC", L"Breath of Fire Recomp",
          SS_CENTER, 44, 26, 572, 40, 201, s->title_font);
    child(L"STATIC", L"v1  \u00B7  USA ROM + Improved patch",
          SS_CENTER, 44, 70, 572, 24, 202, s->body_font);
    child(L"STATIC", L"ROM file", 0, 44, 116, 200, 24, 203, s->bold_font);
    s->path_box = child(L"STATIC", L"", SS_OWNERDRAW, 44, 144, 440, 40,
                        ID_PATH, s->mono_font);
    s->browse = child(L"BUTTON", L"Browse\u2026", BS_OWNERDRAW | WS_TABSTOP, 496, 144,
                      120, 40, ID_BROWSE, s->bold_font);
    s->status = child(L"STATIC", L"", SS_LEFT, 44, 204, 572, 50, ID_STATUS,
                      s->body_font);
    s->bar = child(L"STATIC", L"", SS_OWNERDRAW, 44, 262, 572, 26, ID_BAR,
                   s->body_font);
    s->launch_btn = child(L"BUTTON", L"\u25B6  Launch", BS_OWNERDRAW | WS_TABSTOP, 141,
                          314, 180, 48, ID_LAUNCH, s->bold_font);
    s->quit_btn = child(L"BUTTON", L"Quit", BS_OWNERDRAW | WS_TABSTOP, 339, 314, 180, 48,
                        ID_QUIT, s->bold_font);
    child(L"STATIC", L"v1", 0, 24, 390, 60, 18, 205, s->small_font);
    set_status(*s,
               s->rom.empty()
                   ? "Choose your clean USA Breath of Fire ROM (.gba or "
                     ".zip). First launch builds the game on your PC and "
                     "can take a few minutes."
                   : "Ready. Press Launch to play.",
               false, 0);
    SetFocus(s->launch_btn);
    return 0;
  }
  case WM_PAINT: {
    PAINTSTRUCT ps;
    HDC dc = BeginPaint(window, &ps);
    RECT client;
    GetClientRect(window, &client);
    fill(dc, client, kBg);
    RECT outer = client;
    InflateRect(&outer, -6, -6);
    frame(dc, outer, kGold, 4);
    InflateRect(&outer, -8, -8);
    frame(dc, outer, kHighlight, 2);
    EndPaint(window, &ps);
    return 0;
  }
  case WM_CTLCOLORSTATIC: {
    if (!s)
      break;
    HDC dc = reinterpret_cast<HDC>(wp);
    SetBkMode(dc, TRANSPARENT);
    const int id = GetDlgCtrlID(reinterpret_cast<HWND>(lp));
    SetTextColor(dc, id == 202 ? RGB(0xD8, 0xC5, 0x6A)
                     : id == ID_STATUS && s->error ? kError
                                                   : kText);
    return reinterpret_cast<LRESULT>(s->bg_brush);
  }
  case WM_DRAWITEM:
    if (s)
      draw_item(*s, *reinterpret_cast<DRAWITEMSTRUCT *>(lp));
    return TRUE;
  case WM_COMMAND:
    if (!s)
      break;
    if (LOWORD(wp) == ID_BROWSE)
      on_browse(*s);
    else if (LOWORD(wp) == ID_LAUNCH)
      on_launch(*s);
    else if (LOWORD(wp) == ID_QUIT && !s->busy)
      DestroyWindow(window);
    return 0;
  case WM_CLOSE:
    if (s && s->busy)
      return 0; // Compiling: closing now would leave a half-built cache.
    DestroyWindow(window);
    return 0;
  case WM_DESTROY:
    PostQuitMessage(0);
    return 0;
  }
  return DefWindowProcW(window, msg, wp, lp);
}
} // namespace

std::optional<int> launcher(const fs::path &initial_rom,
                            const LauncherHooks &hooks) {
  LauncherState state;
  state.rom = initial_rom;
  state.hooks = hooks;
  HINSTANCE instance = GetModuleHandleW(nullptr);
  WNDCLASSW cls{};
  cls.lpfnWndProc = launcher_proc;
  cls.hInstance = instance;
  cls.hCursor = LoadCursorW(nullptr, MAKEINTRESOURCEW(32512));
  cls.hIcon = LoadIconW(nullptr, MAKEINTRESOURCEW(32512));
  cls.lpszClassName = L"BOF1RLauncher";
  RegisterClassW(&cls);
  constexpr int width = 660, height = 426;
  RECT rect{0, 0, width, height};
  const DWORD style = WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU |
                      WS_MINIMIZEBOX;
  AdjustWindowRect(&rect, style, FALSE);
  RECT work{};
  SystemParametersInfoW(SPI_GETWORKAREA, 0, &work, 0);
  const int w = rect.right - rect.left, h = rect.bottom - rect.top;
  HWND window = CreateWindowExW(
      0, cls.lpszClassName, L"Breath of Fire Recomp v1", style,
      work.left + (work.right - work.left - w) / 2,
      work.top + (work.bottom - work.top - h) / 2, w, h, nullptr, nullptr,
      instance, &state);
  if (!window)
    fail("Cannot open the launcher window");
  ShowWindow(window, SW_SHOW);
  UpdateWindow(window);
  MSG m;
  while (GetMessageW(&m, nullptr, 0, 0) > 0) {
    if (m.message == WM_KEYDOWN && !state.busy) {
      if (m.wParam == VK_ESCAPE) {
        DestroyWindow(window);
        continue;
      }
      if (m.wParam == VK_RETURN && GetFocus() != state.browse &&
          GetFocus() != state.quit_btn) {
        on_launch(state);
        continue;
      }
    }
    TranslateMessage(&m);
    DispatchMessageW(&m);
  }
  for (HFONT f : {state.title_font, state.body_font, state.bold_font,
                  state.small_font, state.mono_font})
    if (f)
      DeleteObject(f);
  if (state.bg_brush)
    DeleteObject(state.bg_brush);
  UnregisterClassW(cls.lpszClassName, instance);
  if (!state.fatal.empty())
    fail(state.fatal);
  return state.exit_code;
}
} // namespace slim
