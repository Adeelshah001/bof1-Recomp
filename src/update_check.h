// Self-update for player installs, modelled on DWG2Recomp's updater
// (launcher/UpdateService.cs + scripts/Apply-DownloadedUpdate.ps1):
// check the latest GitHub release, prompt before downloading, verify
// the ZIP against the release's SHA256SUMS.txt, then hand the swap to
// a helper copy of this executable that waits for the game to exit,
// replaces the package files, preserves user data, and relaunches —
// the relaunched BOF1R.exe is the new package's setup, which rebuilds
// and installs the updated game (the normal first-run flow).
//
// The running build's version comes from the VERSION file that
// scripts/package-release.py stamps into every player ZIP. Dev
// checkouts have no VERSION file and never check. Any failure is
// fail-soft: log it and launch the game unchanged.
//
// Test hooks (same idea as DWG2's DWG2_TEST_RELEASES):
//   BOF1R_NO_UPDATE_CHECK=1  disable the check entirely
//   BOF1R_UPDATE_CHECK_NOW=1 ignore the once-a-day throttle
//   BOF1R_UPDATE_API_URL=..  override the latest-release JSON URL
//                            (also relaxes the download host allowlist)
//   BOF1R_UPDATE_ASSUME_YES=1 auto-accept the prompts (rig/testing)
#pragma once

#include <algorithm>
#include <array>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <cstring>
#include <filesystem>
#include <fstream>
#include <functional>
#include <sstream>
#include <string>
#include <system_error>
#include <vector>

#ifdef _WIN32
#include <windows.h>
#include <winhttp.h>
#else
#include <cerrno>
#include <csignal>
#include <poll.h>
#include <sys/types.h>
#include <sys/wait.h>
#include <unistd.h>
#endif

namespace bof1r::update {

namespace fs = std::filesystem;

// ---------------------------------------------------------------- SHA-256
// Compact implementation from the FIPS 180-4 spec; used to verify the
// downloaded ZIP on both platforms without another dependency.
class Sha256 {
public:
    Sha256() { Reset(); }
    void Reset() {
        state_ = {0x6a09e667, 0xbb67ae85, 0x3c6ef372, 0xa54ff53a,
                  0x510e527f, 0x9b05688c, 0x1f83d9ab, 0x5be0cd19};
        bits_ = 0;
        used_ = 0;
    }
    void Add(const void* data, std::size_t size) {
        const auto* p = static_cast<const std::uint8_t*>(data);
        bits_ += static_cast<std::uint64_t>(size) * 8;
        while (size) {
            std::size_t take = std::min(size, block_.size() - used_);
            std::memcpy(block_.data() + used_, p, take);
            used_ += take;
            p += take;
            size -= take;
            if (used_ == block_.size()) {
                Compress(block_.data());
                used_ = 0;
            }
        }
    }
    std::array<std::uint8_t, 32> Finish() {
        std::uint64_t bits = bits_;
        std::uint8_t pad = 0x80;
        Add(&pad, 1);
        pad = 0;
        while (used_ != 56) Add(&pad, 1);
        std::array<std::uint8_t, 8> length{};
        for (int i = 0; i < 8; ++i) length[7 - i] = static_cast<std::uint8_t>(bits >> (8 * i));
        // Feed the length block directly: Add() would count it as data.
        std::memcpy(block_.data() + 56, length.data(), 8);
        Compress(block_.data());
        std::array<std::uint8_t, 32> out{};
        for (int i = 0; i < 8; ++i)
            for (int j = 0; j < 4; ++j)
                out[i * 4 + j] = static_cast<std::uint8_t>(state_[i] >> (24 - 8 * j));
        return out;
    }

private:
    static std::uint32_t Rotr(std::uint32_t x, int n) { return (x >> n) | (x << (32 - n)); }
    void Compress(const std::uint8_t* block) {
        static constexpr std::uint32_t k[64] = {
            0x428a2f98, 0x71374491, 0xb5c0fbcf, 0xe9b5dba5, 0x3956c25b, 0x59f111f1, 0x923f82a4, 0xab1c5ed5,
            0xd807aa98, 0x12835b01, 0x243185be, 0x550c7dc3, 0x72be5d74, 0x80deb1fe, 0x9bdc06a7, 0xc19bf174,
            0xe49b69c1, 0xefbe4786, 0x0fc19dc6, 0x240ca1cc, 0x2de92c6f, 0x4a7484aa, 0x5cb0a9dc, 0x76f988da,
            0x983e5152, 0xa831c66d, 0xb00327c8, 0xbf597fc7, 0xc6e00bf3, 0xd5a79147, 0x06ca6351, 0x14292967,
            0x27b70a85, 0x2e1b2138, 0x4d2c6dfc, 0x53380d13, 0x650a7354, 0x766a0abb, 0x81c2c92e, 0x92722c85,
            0xa2bfe8a1, 0xa81a664b, 0xc24b8b70, 0xc76c51a3, 0xd192e819, 0xd6990624, 0xf40e3585, 0x106aa070,
            0x19a4c116, 0x1e376c08, 0x2748774c, 0x34b0bcb5, 0x391c0cb3, 0x4ed8aa4a, 0x5b9cca4f, 0x682e6ff3,
            0x748f82ee, 0x78a5636f, 0x84c87814, 0x8cc70208, 0x90befffa, 0xa4506ceb, 0xbef9a3f7, 0xc67178f2};
        std::uint32_t w[64];
        for (int i = 0; i < 16; ++i)
            w[i] = (std::uint32_t(block[i * 4]) << 24) | (std::uint32_t(block[i * 4 + 1]) << 16) |
                   (std::uint32_t(block[i * 4 + 2]) << 8) | std::uint32_t(block[i * 4 + 3]);
        for (int i = 16; i < 64; ++i) {
            std::uint32_t s0 = Rotr(w[i - 15], 7) ^ Rotr(w[i - 15], 18) ^ (w[i - 15] >> 3);
            std::uint32_t s1 = Rotr(w[i - 2], 17) ^ Rotr(w[i - 2], 19) ^ (w[i - 2] >> 10);
            w[i] = w[i - 16] + s0 + w[i - 7] + s1;
        }
        std::uint32_t a = state_[0], b = state_[1], c = state_[2], d = state_[3];
        std::uint32_t e = state_[4], f = state_[5], g = state_[6], h = state_[7];
        for (int i = 0; i < 64; ++i) {
            std::uint32_t s1 = Rotr(e, 6) ^ Rotr(e, 11) ^ Rotr(e, 25);
            std::uint32_t ch = (e & f) ^ (~e & g);
            std::uint32_t t1 = h + s1 + ch + k[i] + w[i];
            std::uint32_t s0 = Rotr(a, 2) ^ Rotr(a, 13) ^ Rotr(a, 22);
            std::uint32_t maj = (a & b) ^ (a & c) ^ (b & c);
            std::uint32_t t2 = s0 + maj;
            h = g; g = f; f = e; e = d + t1; d = c; c = b; b = a; a = t1 + t2;
        }
        state_[0] += a; state_[1] += b; state_[2] += c; state_[3] += d;
        state_[4] += e; state_[5] += f; state_[6] += g; state_[7] += h;
    }
    std::array<std::uint32_t, 8> state_{};
    std::array<std::uint8_t, 64> block_{};
    std::uint64_t bits_ = 0;
    std::size_t used_ = 0;
};

inline std::string HexDigest(const std::array<std::uint8_t, 32>& digest) {
    static constexpr char kHex[] = "0123456789abcdef";
    std::string out;
    for (auto byte : digest) {
        out += kHex[byte >> 4];
        out += kHex[byte & 15];
    }
    return out;
}

inline bool Sha256File(const fs::path& path, std::string& hex) {
    std::ifstream input(path, std::ios::binary);
    if (!input) return false;
    Sha256 sha;
    std::array<char, 65536> buffer{};
    while (input) {
        input.read(buffer.data(), buffer.size());
        if (input.gcount()) sha.Add(buffer.data(), static_cast<std::size_t>(input.gcount()));
    }
    hex = HexDigest(sha.Finish());
    return true;
}

// ---------------------------------------------------------------- helpers
inline std::string Trim(const std::string& text) {
    std::size_t first = text.find_first_not_of(" \t\r\n");
    if (first == std::string::npos) return {};
    return text.substr(first, text.find_last_not_of(" \t\r\n") - first + 1);
}

inline std::string ReadTextFile(const fs::path& path) {
    std::ifstream input(path, std::ios::binary);
    if (!input) return {};
    std::ostringstream stream;
    stream << input.rdbuf();
    return stream.str();
}

inline void Log(const fs::path& install, const std::string& message) {
    std::error_code ec;
    fs::create_directories(install / "logs", ec);
    std::ofstream log(install / "logs" / "update.log", std::ios::app);
    if (log) log << message << "\n";
}

inline bool EnvSet(const char* name) {
    const char* value = std::getenv(name);
    return value && std::string(value) == "1";
}

inline std::string EnvValue(const char* name) {
    const char* value = std::getenv(name);
    return value ? value : "";
}

// DWG2Recomp's VersionNumber: v0.3 and v03 are the same release;
// unparseable text is -1 and never counts as newer.
inline long long VersionNumber(const std::string& text) {
    std::size_t i = 0;
    if (i < text.size() && (text[i] == 'v' || text[i] == 'V')) ++i;
    long long parts[3] = {0, 0, 0};
    int groups = 0;
    for (int part = 0; part < 3; ++part) {
        if (i >= text.size() || text[i] < '0' || text[i] > '9') break;
        long long value = 0;
        while (i < text.size() && text[i] >= '0' && text[i] <= '9') {
            value = value * 10 + (text[i] - '0');
            if (value > 999) return -1;
            ++i;
        }
        parts[part] = value;
        ++groups;
        if (i < text.size() && text[i] == '.') ++i;
        else break;
    }
    if (groups == 0) return -1;
    // A preview/prerelease suffix (v0.0-omni-preview, v0.4-rc1) is not
    // a stable release: it must never compare as version 0 and offer
    // to overwrite the preview build.
    if (i != text.size()) return -1;
    if (groups == 1) return parts[0] * 1000;  // v3 -> version 0.3.0
    return parts[0] * 1000000 + parts[1] * 1000 + parts[2];
}

inline std::string InstalledVersion(const fs::path& install) {
    return Trim(ReadTextFile(install / "VERSION"));
}

// ---------------------------------------------------------------- HTTP
inline bool AllowedDownloadUrl(const std::string& url) {
    if (!EnvValue("BOF1R_UPDATE_API_URL").empty()) return true;  // test hook
    if (url.rfind("https://", 0) != 0) return false;
    std::string host = url.substr(8, url.find_first_of("/?#", 8) - 8);
    // No userinfo, port or backslash tricks: the host must be exactly
    // one of the names below, and different URL parsers disagree on
    // how those characters split a URL.
    if (host.find_first_of("@:\\") != std::string::npos) return false;
    if (host == "github.com" || host == "api.github.com") return true;
    const std::string suffix = ".githubusercontent.com";
    return host.size() > suffix.size() &&
           host.compare(host.size() - suffix.size(), suffix.size(), suffix) == 0;
}

#ifdef _WIN32
inline std::wstring Widen(const std::string& text) {
    if (text.empty()) return {};
    int size = MultiByteToWideChar(CP_UTF8, 0, text.data(), static_cast<int>(text.size()), nullptr, 0);
    std::wstring out(static_cast<std::size_t>(size), L'\0');
    MultiByteToWideChar(CP_UTF8, 0, text.data(), static_cast<int>(text.size()), out.data(), size);
    return out;
}

// One WinHTTP GET. When `to_file` is set the body streams to that file
// and `body` stays empty; progress (if given) reports bytes so far.
inline bool HttpGet(const std::string& url, int timeout_ms, std::string& body,
                    const fs::path& to_file = {}, const std::function<void(std::uint64_t)>& progress = {}) {
    // Split scheme://host[:port]/path by hand; the URLs involved are
    // the GitHub API and its download redirects only.
    std::size_t scheme_end = url.find("://");
    if (scheme_end == std::string::npos) return false;
    bool secure = url.compare(0, scheme_end, "https") == 0;
    std::size_t host_begin = scheme_end + 3;
    std::size_t path_begin = url.find('/', host_begin);
    std::string host_port = url.substr(host_begin, (path_begin == std::string::npos
                                                       ? url.size() : path_begin) - host_begin);
    std::string tail = path_begin == std::string::npos ? "/" : url.substr(path_begin);
    std::string hostname = host_port;
    INTERNET_PORT port = secure ? INTERNET_DEFAULT_HTTPS_PORT : INTERNET_DEFAULT_HTTP_PORT;
    if (std::size_t colon = host_port.rfind(':'); colon != std::string::npos) {
        hostname = host_port.substr(0, colon);
        port = static_cast<INTERNET_PORT>(std::atoi(host_port.substr(colon + 1).c_str()));
    }

    HINTERNET session = WinHttpOpen(L"BOF1R-Updater", WINHTTP_ACCESS_TYPE_AUTOMATIC_PROXY,
                                    WINHTTP_NO_PROXY_NAME, WINHTTP_NO_PROXY_BYPASS, 0);
    if (!session) return false;
    // timeout_ms is the caller's TOTAL budget for the silent metadata
    // calls (the 5s startup check, the sums fetch): split it across
    // the resolve/connect/send/receive phases instead of granting it
    // to each phase (4x the budget). Confirmed downloads keep the
    // full per-phase timeout.
    if (timeout_ms <= 10000) {
        WinHttpSetTimeouts(session, timeout_ms * 3 / 10, timeout_ms * 3 / 10,
                           timeout_ms / 5, timeout_ms / 5);
    } else {
        WinHttpSetTimeouts(session, timeout_ms, timeout_ms, timeout_ms, timeout_ms);
    }
    HINTERNET connection = WinHttpConnect(session, Widen(hostname).c_str(), port, 0);
    HINTERNET request = connection ? WinHttpOpenRequest(
        connection, L"GET", Widen(tail).c_str(), nullptr, WINHTTP_NO_REFERER,
        WINHTTP_DEFAULT_ACCEPT_TYPES, secure ? WINHTTP_FLAG_SECURE : 0) : nullptr;
    bool ok = false;
    if (request && WinHttpSendRequest(request, WINHTTP_NO_ADDITIONAL_HEADERS, 0,
                                      WINHTTP_NO_REQUEST_DATA, 0, 0, 0) &&
        WinHttpReceiveResponse(request, nullptr)) {
        DWORD status = 0, status_size = sizeof(status);
        WinHttpQueryHeaders(request, WINHTTP_QUERY_STATUS_CODE | WINHTTP_QUERY_FLAG_NUMBER,
                            WINHTTP_HEADER_NAME_BY_INDEX, &status, &status_size, WINHTTP_NO_HEADER_INDEX);
        if (status == 200) {
            std::ofstream file;
            if (!to_file.empty()) file.open(to_file, std::ios::binary);
            if (to_file.empty() || file) {
                ok = true;
                std::uint64_t total = 0;
                for (;;) {
                    DWORD available = 0;
                    if (!WinHttpQueryDataAvailable(request, &available)) { ok = false; break; }
                    if (!available) break;
                    std::vector<char> chunk(available);
                    DWORD read = 0;
                    if (!WinHttpReadData(request, chunk.data(), available, &read)) { ok = false; break; }
                    total += read;
                    if (total > 400ull * 1024 * 1024) { ok = false; break; }
                    if (file) file.write(chunk.data(), read);
                    else body.append(chunk.data(), read);
                    if (progress) progress(total);
                }
                if (file && !file.good()) ok = false;
            }
        }
    }
    if (request) WinHttpCloseHandle(request);
    if (connection) WinHttpCloseHandle(connection);
    WinHttpCloseHandle(session);
    return ok;
}
#else
// Fork/exec without a shell: release metadata never becomes shell text.
// deadline_ms (capture path only): hard wall-clock cap — the child is
// killed when it expires, so a peer that trickles bytes cannot hold
// the caller past the budget the way an idle timeout allows.
inline bool RunProcess(const std::vector<std::string>& argv, std::string* capture = nullptr,
                       int deadline_ms = 0) {
    int pipefd[2] = {-1, -1};
    if (capture && pipe(pipefd) != 0) return false;
    pid_t pid = fork();
    if (pid < 0) {
        if (capture) {
            close(pipefd[0]);
            close(pipefd[1]);
        }
        return false;
    }
    if (pid == 0) {
        if (capture) {
            dup2(pipefd[1], STDOUT_FILENO);
            close(pipefd[0]);
            close(pipefd[1]);
        }
        std::vector<char*> args;
        for (const auto& arg : argv) args.push_back(const_cast<char*>(arg.c_str()));
        args.push_back(nullptr);
        execvp(args[0], args.data());
        _exit(127);
    }
    bool expired = false;
    if (capture) {
        close(pipefd[1]);
        char buffer[8192];
        const auto deadline = std::chrono::steady_clock::now() +
                              std::chrono::milliseconds(deadline_ms);
        for (;;) {
            int wait_ms = -1;
            if (deadline_ms > 0) {
                wait_ms = static_cast<int>(std::chrono::duration_cast<std::chrono::milliseconds>(
                                               deadline - std::chrono::steady_clock::now())
                                               .count());
                if (wait_ms <= 0) { expired = true; break; }
            }
            pollfd pfd{pipefd[0], POLLIN, 0};
            int ready = poll(&pfd, 1, wait_ms);
            if (ready == 0) { expired = true; break; }
            if (ready < 0) {
                if (errno == EINTR) continue;
                break;
            }
            ssize_t got = read(pipefd[0], buffer, sizeof(buffer));
            if (got < 0 && errno == EINTR) continue;
            if (got <= 0) break;
            capture->append(buffer, static_cast<std::size_t>(got));
            // Past the capture cap the child is no longer wanted:
            // expire it so it is killed below instead of blocking
            // the waitpid until it decides to finish.
            if (capture->size() > 1024 * 1024) { expired = true; break; }
        }
        close(pipefd[0]);
        if (expired) kill(pid, SIGKILL);
    }
    int status = 0;
    // An interrupted waitpid leaves status untouched (reads as exit
    // code 0) and the child unreaped; retry through EINTR.
    while (waitpid(pid, &status, 0) < 0 && errno == EINTR) {
    }
    if (expired) return false;
    return WIFEXITED(status) && WEXITSTATUS(status) == 0;
}

inline bool HttpGet(const std::string& url, int timeout_ms, std::string& body,
                    const fs::path& to_file = {}, const std::function<void(std::uint64_t)>& = {}) {
    if (!to_file.empty()) {
        if (RunProcess({"curl", "-fSL", "--connect-timeout", "3", "--max-time", "600", "-o",
                        to_file.string(), url}))
            return true;
        return RunProcess({"wget", "-q", "--timeout=5", "--tries=1", "-O", to_file.string(), url});
    }
    // One total budget across curl + the wget fallback. Before, a
    // server that accepted but never answered cost curl's full cap
    // PLUS wget's 5s (10s total), and a trickling server held wget
    // forever (its --timeout is idle-only). Now each attempt gets a
    // hard deadline and wget only what is left of the budget; a curl
    // that is simply missing fails in milliseconds, so wget still
    // gets its fair shot inside the same budget.
    std::string seconds = std::to_string(std::max(5, timeout_ms / 1000));
    // 100ms of the budget is reserved for process spawn/reap overhead
    // so the measured total stays inside the caller's timeout.
    const int budget_ms = std::max(5, timeout_ms / 1000) * 1000 - 100;
    const auto start = std::chrono::steady_clock::now();
    if (RunProcess({"curl", "-fsSL", "--connect-timeout", "3", "--max-time", seconds, url},
                   &body, budget_ms))
        return true;
    body.clear();
    int left_ms = budget_ms - static_cast<int>(std::chrono::duration_cast<std::chrono::milliseconds>(
                                                   std::chrono::steady_clock::now() - start)
                                                   .count());
    if (left_ms <= 0) return false;  // curl spent the whole budget: no fallback burn
    return RunProcess({"wget", "-q", "--timeout=5", "--tries=1", "-O", "-", url}, &body,
                      left_ms);
}
#endif

// ---------------------------------------------------------------- JSON bits
// Find `"key"` at or after `from`, then return its string value.
inline bool JsonString(const std::string& json, const std::string& key, std::size_t from,
                       std::string& value, std::size_t* after = nullptr,
                       std::size_t limit = std::string::npos) {
    std::string token = "\"" + key + "\"";
    std::size_t at = json.find(token, from);
    if (at == std::string::npos || at >= limit) return false;
    at = json.find(':', at + token.size());
    if (at == std::string::npos) return false;
    at = json.find('"', at + 1);
    if (at == std::string::npos) return false;
    // Scan for the closing quote, honouring backslash escapes: an
    // escaped quote inside the value must not end it early.
    std::string out;
    std::size_t end = at + 1;
    for (;;) {
        if (end >= json.size() || end >= limit) return false;
        char c = json[end];
        if (c == '"') break;
        if (c == '\\') {
            if (end + 1 >= json.size()) return false;
            char esc = json[end + 1];
            out += esc == 'n' ? '\n' : esc == 't' ? '\t' : esc == 'r' ? '\r' : esc;
            end += 2;
        } else {
            out += c;
            ++end;
        }
    }
    value = out;
    if (after) *after = end + 1;
    return true;
}

struct LatestRelease {
    std::string tag, zip_name, zip_url, sums_url;
    std::uint64_t zip_bytes = 0;
};

inline bool ParseLatest(const std::string& json, const std::string& platform, LatestRelease& out) {
    if (!JsonString(json, "tag_name", 0, out.tag)) return false;
    out.zip_name = "BOF1R-" + out.tag + "-" + platform + "-x86_64.zip";
    // Walk the asset objects: each "name" is followed, inside the same
    // object, by "size" and then "browser_download_url". Start at the
    // assets array — the release object has its own "name" field
    // before it, which would misalign the pairing.
    std::size_t at = json.find("\"assets\"");
    if (at == std::string::npos) return false;
    at = json.find('[', at);
    if (at == std::string::npos) return false;
    // Bound the walk to the assets array: find its closing ']',
    // skipping string literals, so "name"-like text in the release
    // body (or any later JSON) cannot be mistaken for an asset.
    std::size_t assets_end = json.size();
    {
        int depth = 0;
        bool in_string = false, escaped = false;
        for (std::size_t i = at; i < json.size(); ++i) {
            char c = json[i];
            if (in_string) {
                if (escaped) escaped = false;
                else if (c == '\\') escaped = true;
                else if (c == '"') in_string = false;
            } else if (c == '"') in_string = true;
            else if (c == '[' || c == '{') ++depth;
            else if (c == ']' || c == '}') {
                if (--depth == 0) { assets_end = i; break; }
            }
        }
    }
    std::string name;
    while (JsonString(json, "name", at, name, &at, assets_end)) {
        std::size_t size_at = json.find("\"size\"", at);
        std::string url;
        std::size_t url_after = 0;
        if (!JsonString(json, "browser_download_url", at, url, &url_after, assets_end)) return false;
        if (name == out.zip_name) {
            out.zip_url = url;
            if (size_at != std::string::npos && size_at < url_after) {
                std::size_t colon = json.find(':', size_at);
                if (colon != std::string::npos && colon < url_after)
                    out.zip_bytes = std::strtoull(json.c_str() + colon + 1, nullptr, 10);
            }
        }
        if (name == "SHA256SUMS.txt") out.sums_url = url;
        at = url_after;
    }
    return !out.zip_url.empty() && !out.sums_url.empty();
}

// The workflow writes SHA256SUMS.txt with `sha256sum ./*.zip`, so the
// file names in it carry a leading "./" — strip it before comparing.
inline bool ExpectedZipHash(const std::string& sums, const std::string& zip_name, std::string& hash) {
    std::istringstream lines(sums);
    std::string line;
    while (std::getline(lines, line)) {
        std::size_t split = line.find(' ');
        if (split == std::string::npos || split < 64) continue;
        std::string name = Trim(line.substr(split + 1));
        if (!name.empty() && name[0] == '*') name.erase(name.begin());
        if (name.rfind("./", 0) == 0) name.erase(0, 2);
        if (name == zip_name) {
            hash = line.substr(0, 64);
            return true;
        }
    }
    return false;
}

// ---------------------------------------------------------------- prompt/UI
#ifndef _WIN32
// True when a GUI prompt can actually be shown: a display exists and
// zenity is findable on PATH. Without this, PromptYesNo's false means
// both "user said no" and "no prompt was possible".
inline bool PromptAvailable() {
    if (!std::getenv("DISPLAY") && !std::getenv("WAYLAND_DISPLAY")) return false;
    const char* path = std::getenv("PATH");
    if (!path) return false;
    std::string dirs = path;
    for (std::size_t begin = 0;;) {
        std::size_t colon = dirs.find(':', begin);
        std::string dir = dirs.substr(begin, colon == std::string::npos
                                                 ? std::string::npos : colon - begin);
        if (!dir.empty() && access((dir + "/zenity").c_str(), X_OK) == 0) return true;
        if (colon == std::string::npos) return false;
        begin = colon + 1;
    }
}
#endif

inline bool PromptYesNo(const std::string& title, const std::string& text) {
    if (EnvSet("BOF1R_UPDATE_ASSUME_YES")) return true;
#ifdef _WIN32
    std::wstring wide_title = Widen(title), wide_text = Widen(text);
    return MessageBoxW(nullptr, wide_text.c_str(), wide_title.c_str(),
                       MB_YESNO | MB_ICONQUESTION | MB_DEFBUTTON2 | MB_SETFOREGROUND) == IDYES;
#else
    bool gui = std::getenv("DISPLAY") || std::getenv("WAYLAND_DISPLAY");
    if (gui && RunProcess({"zenity", "--question", "--title", title, "--text", text, "--no-wrap"}))
        return true;
    return false;
#endif
}

inline void PromptInfo(const std::string& title, const std::string& text) {
    if (EnvSet("BOF1R_UPDATE_ASSUME_YES")) return;
#ifdef _WIN32
    MessageBoxW(nullptr, Widen(text).c_str(), Widen(title).c_str(), MB_OK | MB_ICONINFORMATION);
#else
    bool gui = std::getenv("DISPLAY") || std::getenv("WAYLAND_DISPLAY");
    if (gui) RunProcess({"zenity", "--info", "--title", title, "--text", text, "--no-wrap"});
#endif
}

#ifdef _WIN32
// Minimal download feedback: a small window whose caption text carries
// the percentage; messages are pumped between chunks.
class ProgressWindow {
public:
    ProgressWindow() {
        WNDCLASSW wc{};
        wc.lpfnWndProc = DefWindowProcW;
        wc.hInstance = GetModuleHandleW(nullptr);
        wc.lpszClassName = L"BOF1RUpdateProgress";
        RegisterClassW(&wc);
        window_ = CreateWindowExW(WS_EX_TOPMOST, wc.lpszClassName, L"Breath of Fire Recomp — Update",
                                  WS_OVERLAPPED | WS_CAPTION | WS_SYSMENU, CW_USEDEFAULT, CW_USEDEFAULT,
                                  420, 90, nullptr, nullptr, wc.hInstance, nullptr);
        label_ = CreateWindowExW(0, L"STATIC", L"Downloading update...", WS_CHILD | WS_VISIBLE,
                                 16, 20, 380, 24, window_, nullptr, wc.hInstance, nullptr);
        ShowWindow(window_, SW_SHOW);
        Pump();
    }
    ~ProgressWindow() { if (window_) DestroyWindow(window_); }
    void Set(std::uint64_t done, std::uint64_t total) {
        if (!window_ || !total) return;
        int percent = static_cast<int>(done * 100 / total);
        if (percent == last_) return;
        last_ = percent;
        SetWindowTextW(label_, (L"Downloading update... " + std::to_wstring(percent) + L"%").c_str());
        Pump();
    }
    void Text(const wchar_t* text) {
        if (window_) SetWindowTextW(label_, text);
        Pump();
    }

private:
    void Pump() {
        MSG message{};
        while (PeekMessageW(&message, nullptr, 0, 0, PM_REMOVE)) {
            TranslateMessage(&message);
            DispatchMessageW(&message);
        }
    }
    HWND window_{}, label_{};
    int last_ = -1;
};
#endif

// ---------------------------------------------------------------- state
struct CheckState {
    long long last_check = 0;
    std::string declined;
};

inline fs::path StatePath(const fs::path& install) {
    return install / "LocalBuild" / "update-check.txt";
}

inline CheckState ReadState(const fs::path& install) {
    CheckState state;
    std::istringstream lines(ReadTextFile(StatePath(install)));
    std::string line;
    if (std::getline(lines, line)) state.last_check = std::atoll(line.c_str());
    if (std::getline(lines, line)) state.declined = Trim(line);
    return state;
}

inline void WriteState(const fs::path& install, const CheckState& state) {
    std::error_code ec;
    fs::create_directories(StatePath(install).parent_path(), ec);
    std::ofstream out(StatePath(install), std::ios::trunc);
    if (out) out << state.last_check << "\n" << state.declined << "\n";
}

// ---------------------------------------------------------------- the swap
inline bool Preserved(const std::string& relative) {
    static const char* kDirs[] = {"game-data", "Saves", "LocalBuild", "cache", "logs", "overlay_toolchain"};
    for (const char* dir : kDirs) {
        if (relative == dir || relative.rfind(std::string(dir) + "/", 0) == 0) return true;
    }
    static const char* kFiles[] = {
        "config.ini", "SDL2.dll", "icon.ico",
        "Breath of Fire (USA).zip", "Breath of Fire (USA).gba",
        "Breath of Fire Improved (GBA) - RHDN 3214.7z", "Breath of Fire Improved 2.2.ips",
        "gba_bios.bin", "gbarecomp-cli-windows-x86_64.zip",
    };
    // Root-relative only: a same-named file under a subdirectory
    // (e.g. preparation/SDL2-*/lib/x64/SDL2.dll) is package content
    // and must update, not user data to preserve.
    for (const char* file : kFiles) if (relative == file) return true;
    return false;
}

// A manifest name is only ever a plain relative path inside the
// package. Anything else (.., backslashes, a drive colon, an absolute
// path) would let the copy/orphan-removal in ApplyUpdate escape the
// install root — or slip past Preserved()'s forward-slash matching —
// so such entries are dropped here, at the single point every
// manifest flows through.
inline bool SafeRelativePath(std::string& name) {
    while (name.rfind("./", 0) == 0) name.erase(0, 2);
    if (name.empty() || name.front() == '/' ||
        name.find('\\') != std::string::npos ||
        name.find(':') != std::string::npos) {
        return false;
    }
    for (std::size_t at = 0;;) {
        std::size_t slash = name.find('/', at);
        std::string part = name.substr(at, slash == std::string::npos
                                              ? std::string::npos : slash - at);
        if (part.empty() || part == "..") return false;
        if (slash == std::string::npos) return true;
        at = slash + 1;
    }
}

inline std::vector<std::string> ManifestFiles(const fs::path& package) {
    std::vector<std::string> files;
    std::istringstream lines(ReadTextFile(package / "SHA256SUMS.txt"));
    std::string line;
    while (std::getline(lines, line)) {
        std::size_t split = line.find("  ");
        if (split == std::string::npos) continue;
        std::string name = Trim(line.substr(split + 2));
        if (SafeRelativePath(name)) files.push_back(name);
    }
    return files;
}

inline bool WaitForProcess(long long pid) {
    // A non-positive pid is a broken invocation, not a dead process:
    // on Linux kill(0, 0) probes our own process group and would
    // report "alive" for the full timeout.
    if (pid <= 0) return false;
#ifdef _WIN32
    HANDLE process = OpenProcess(SYNCHRONIZE, FALSE, static_cast<DWORD>(pid));
    if (!process) return true;  // already gone
    DWORD result = WaitForSingleObject(process, 120000);
    CloseHandle(process);
    return result == WAIT_OBJECT_0;
#else
    for (int i = 0; i < 1200; ++i) {
        // The only caller waits on its own parent (the game). If we
        // were reparented, the game is gone even if its pid has been
        // recycled by an unrelated process.
        if (getppid() != static_cast<pid_t>(pid)) return true;
        if (kill(static_cast<pid_t>(pid), 0) != 0) return true;
        usleep(100000);
    }
    return false;
#endif
}

inline bool Launch(const fs::path& program, const fs::path& cwd) {
#ifdef _WIN32
    std::wstring command = L"\"" + program.native() + L"\"";
    STARTUPINFOW startup{sizeof(startup)};
    PROCESS_INFORMATION process{};
    if (!CreateProcessW(program.c_str(), command.data(), nullptr, nullptr, FALSE, 0,
                        nullptr, cwd.c_str(), &startup, &process)) return false;
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
    return true;
#else
    pid_t pid = fork();
    if (pid < 0) return false;
    if (pid == 0) {
        if (chdir(cwd.c_str()) == 0) execl(program.c_str(), program.c_str(), nullptr);
        _exit(127);
    }
    return true;
#endif
}

// Runs in a copied helper executable after the game has exited.
// argv form: --apply-update <install root> <staged package> <game pid>
inline int ApplyUpdate(const fs::path& root, const fs::path& stage, long long game_pid) {
    Log(root, "apply-update: helper started");
    if (!WaitForProcess(game_pid)) {
        Log(root, "apply-update: game did not exit in time; aborting");
        return 1;
    }
    std::string version = Trim(ReadTextFile(stage / "VERSION"));
    if (version.empty() || !fs::exists(stage / "BOF1R.exe") || !fs::exists(stage / "SHA256SUMS.txt")) {
        Log(root, "apply-update: staged package is incomplete; aborting");
        return 1;
    }
    auto old_files = ManifestFiles(root);
    auto new_files = ManifestFiles(stage);
    std::error_code ec;
    // Copy the new package over the install, user data excluded. The
    // executable goes last so a half-copied tree never has a new
    // BOF1R.exe pointing at old support files. VERSION is held back
    // entirely and stamped at the very end (below): it is the
    // install's version of record, so an interrupted copy must leave
    // the old version standing and the next launch retries.
    std::vector<std::string> order = new_files;
    std::stable_partition(order.begin(), order.end(),
                          [](const std::string& name) { return name != "BOF1R.exe"; });
    for (const std::string& name : order) {
        if (name == "VERSION") continue;
        if (Preserved(name)) continue;
        fs::path from = stage / fs::path(name);
        fs::path to = root / fs::path(name);
        fs::create_directories(to.parent_path(), ec);
        fs::copy_file(from, to, fs::copy_options::overwrite_existing, ec);
#ifdef _WIN32
        // The game has just exited, but AV scanners and kernel
        // image-section teardown briefly keep holding BOF1R.exe. Retry
        // that one copy instead of aborting the swap with new support
        // files and the old executable in place.
        for (int attempt = 0; ec && name == "BOF1R.exe" && attempt < 10; ++attempt) {
            Sleep(100);
            ec.clear();
            fs::copy_file(from, to, fs::copy_options::overwrite_existing, ec);
        }
#endif
        if (ec) {
            Log(root, "apply-update: copy failed for " + name + ": " + ec.message());
            return 1;
        }
    }
    // SHA256SUMS.txt is not listed inside itself, so the copy loop
    // above never refreshes it; copy it explicitly or the next
    // update's orphan cleanup reads a stale manifest.
    ec.clear();
    fs::copy_file(stage / "SHA256SUMS.txt", root / "SHA256SUMS.txt",
                  fs::copy_options::overwrite_existing, ec);
    if (ec) {
        Log(root, "apply-update: copy failed for SHA256SUMS.txt: " + ec.message());
        return 1;
    }
    // Last write of the swap: the version stamp. Only now does the
    // install claim the new release.
    ec.clear();
    fs::copy_file(stage / "VERSION", root / "VERSION",
                  fs::copy_options::overwrite_existing, ec);
    if (ec) {
        Log(root, "apply-update: copy failed for VERSION: " + ec.message());
        return 1;
    }
    // Remove files the old package owned that the new one dropped.
    for (const std::string& name : old_files) {
        if (Preserved(name)) continue;
        if (std::find(new_files.begin(), new_files.end(), name) != new_files.end()) continue;
        fs::remove(root / fs::path(name), ec);
        ec.clear();
    }
    // Marker for the Windows setup: rebuild + install automatically.
    {
        fs::path marker = root / "LocalBuild" / "update" / "pending.txt";
        fs::create_directories(marker.parent_path(), ec);
        std::ofstream out(marker, std::ios::trunc);
        if (out) out << version << "\n";
    }
#ifndef _WIN32
    fs::permissions(root / "BOF1R.exe",
                    fs::perms::owner_exec | fs::perms::group_exec | fs::perms::others_exec,
                    fs::perm_options::add, ec);
#endif
    Log(root, "apply-update: installed " + version + "; relaunching");
    fs::remove_all(root / "LocalBuild" / "update" / "stage", ec);
    if (!Launch(root / "BOF1R.exe", root)) {
        Log(root, "apply-update: relaunch failed");
        return 1;
    }
    return 0;
}

// ---------------------------------------------------------------- the check
// Returns true when an update helper was launched and the caller must
// exit instead of starting the game.
inline bool RunStartupCheck(const fs::path& install, const fs::path& exe_file) {
    if (EnvSet("BOF1R_NO_UPDATE_CHECK")) return false;
    // A previous update's helper copy is stale once the game is
    // running again; drop it so it never accumulates in
    // LocalBuild/update. The running executable is BOF1R.exe, never
    // the helper, so this is always safe here; a failure is ignored.
    {
        std::error_code stale_ec;
        fs::remove(install / "LocalBuild" / "update" / "BOF1R-update.exe", stale_ec);
    }
    std::error_code private_marker_error;
    if (fs::is_regular_file(install / "preparation/private-rom-only", private_marker_error)) return false;
    std::string current = InstalledVersion(install);
    const auto current_version = VersionNumber(current);
    if (current_version < 0) return false;  // Unstamped and preview builds do not update.
    CheckState state = ReadState(install);
    long long now = std::chrono::duration_cast<std::chrono::seconds>(
                        std::chrono::system_clock::now().time_since_epoch()).count();
    if (!EnvSet("BOF1R_UPDATE_CHECK_NOW") && state.last_check && now - state.last_check < 24 * 3600)
        return false;
    state.last_check = now;
    WriteState(install, state);

    std::string api = EnvValue("BOF1R_UPDATE_API_URL");
    if (api.empty()) api = "https://api.github.com/repos/Adeelshah001/bof1-Recomp/releases/latest";
    std::string json;
    if (!HttpGet(api, 5000, json) || json.empty()) {
        Log(install, "update check: release query failed (offline?)");
        return false;
    }
#ifdef _WIN32
    const std::string platform = "windows";
#elif defined(__APPLE__)
    // Deliberately the release's macOS asset name: package-release.py
    // ships BOF1R-<tag>-macos-universal.zip (no -x86_64 suffix) and it
    // carries no BOF1R.exe for the helper swap, so ParseLatest below
    // matches nothing on macOS and the C++ updater stays silent there.
    // That is intended: Omni (scripts/omni-update.py) owns macOS
    // updates. Previously this fell through to "linux" and offered
    // macOS players the Linux ZIP.
    const std::string platform = "macos-universal";
#else
    const std::string platform = "linux";
#endif
    LatestRelease latest;
    if (!ParseLatest(json, platform, latest) || VersionNumber(latest.tag) <= current_version) {
        Log(install, "update check: no newer release (current " + current + ")");
        return false;
    }
    if (state.declined == latest.tag && !EnvSet("BOF1R_UPDATE_CHECK_NOW")) return false;
    Log(install, "update check: " + latest.tag + " available (current " + current + ")");
    if (!PromptYesNo("Breath of Fire Recomp — Update available",
                     "Breath of Fire Recomp " + latest.tag + " is available (you have " + current +
                         ").\n\nDownload and install it now? The game will close, update, "
                         "rebuild, and relaunch. Your saves, game data and settings are kept.")) {
#ifndef _WIN32
        // No prompt was shown (no display / no zenity): that is not a
        // decline, so don't suppress future prompts for this release.
        if (!PromptAvailable()) {
            Log(install, "update check: no GUI prompt available; not recording a decline");
            return false;
        }
#endif
        state.declined = latest.tag;
        WriteState(install, state);
        Log(install, "update check: declined " + latest.tag);
        return false;
    }
    if (!AllowedDownloadUrl(latest.zip_url) || !AllowedDownloadUrl(latest.sums_url)) {
        Log(install, "update check: unexpected download address");
        return false;
    }
    fs::path work = install / "LocalBuild" / "update";
    std::error_code ec;
    fs::remove_all(work / "stage", ec);
    fs::create_directories(work / "stage", ec);
    fs::path zip = work / "update.zip";
    std::string sums, sink;
    bool ok = HttpGet(latest.sums_url, 10000, sums) && !sums.empty();
    if (ok) {
#ifdef _WIN32
        ProgressWindow progress;
        ok = HttpGet(latest.zip_url, 30000, sink, zip,
                     [&](std::uint64_t done) { progress.Set(done, latest.zip_bytes); });
#else
        ok = HttpGet(latest.zip_url, 30000, sink, zip);
#endif
    }
    std::string expected;
    if (ok) ok = ExpectedZipHash(sums, latest.zip_name, expected);
    // SHA256SUMS.txt is normally lowercase, but a republished file may
    // carry uppercase hex; HexDigest() is lowercase, so fold the
    // expected value before comparing.
    for (char& c : expected) {
        if (c >= 'A' && c <= 'F') c = static_cast<char>(c - 'A' + 'a');
    }
    std::string actual;
    if (ok) ok = Sha256File(zip, actual) && actual == expected;
    if (!ok) {
        Log(install, "update check: download or verification failed");
        PromptInfo("Breath of Fire Recomp — Update",
                   "The update could not be downloaded or verified. Your current "
                   "installation is unchanged and the game will start normally.");
        fs::remove(zip, ec);
        return false;
    }
    Log(install, "update check: " + latest.zip_name + " verified against SHA256SUMS.txt");
    // Extract: Windows tar.exe ships with Windows 10/11 (already a
    // documented requirement); Linux setup guarantees python3.
    bool extracted = false;
    fs::path stage_root = work / "stage";
#ifdef _WIN32
    {
        std::wstring command = L"tar.exe -xf \"" + zip.native() + L"\" -C \"" + stage_root.native() + L"\"";
        STARTUPINFOW startup{sizeof(startup)};
        PROCESS_INFORMATION process{};
        if (CreateProcessW(nullptr, command.data(), nullptr, nullptr, FALSE, CREATE_NO_WINDOW,
                           nullptr, nullptr, &startup, &process)) {
            WaitForSingleObject(process.hProcess, INFINITE);
            DWORD code = 1;
            GetExitCodeProcess(process.hProcess, &code);
            extracted = code == 0;
            CloseHandle(process.hThread);
            CloseHandle(process.hProcess);
        }
    }
#else
    extracted = RunProcess({"python3", "-m", "zipfile", "-e", zip.string(), stage_root.string()});
#endif
    fs::path package = stage_root / "Breath of Fire Recomp";
    if (!fs::exists(package / "BOF1R.exe")) package = stage_root;
    if (!extracted || Trim(ReadTextFile(package / "VERSION")) != latest.tag) {
        Log(install, "update check: extraction failed or version mismatch");
        PromptInfo("Breath of Fire Recomp — Update",
                   "The update package could not be prepared. Your current "
                   "installation is unchanged and the game will start normally.");
        fs::remove(zip, ec);
        fs::remove_all(stage_root, ec);
        return false;
    }
#ifndef _WIN32
    fs::permissions(package / "BOF1R.exe", fs::perms::owner_exec, fs::perm_options::add, ec);
#endif
    fs::remove(zip, ec);
    // Hand the swap to a helper copy of this executable (the running
    // BOF1R.exe cannot overwrite itself), then exit.
    fs::path helper = work / "BOF1R-update.exe";
    fs::copy_file(exe_file, helper, fs::copy_options::overwrite_existing, ec);
    if (ec) {
        Log(install, "update check: could not stage the update helper");
        ec.clear();
        fs::remove_all(stage_root, ec);
        return false;
    }
#ifndef _WIN32
    fs::permissions(helper, fs::perms::owner_exec, fs::perm_options::add, ec);
#endif
    long long pid = 0;
#ifdef _WIN32
    pid = GetCurrentProcessId();
    std::wstring command = L"\"" + helper.native() + L"\" --apply-update \"" + install.native() +
                           L"\" \"" + package.native() + L"\" " + std::to_wstring(pid);
    STARTUPINFOW startup{sizeof(startup)};
    PROCESS_INFORMATION process{};
    if (!CreateProcessW(helper.c_str(), command.data(), nullptr, nullptr, FALSE, 0,
                        nullptr, install.c_str(), &startup, &process)) {
        ec.clear();
        fs::remove_all(stage_root, ec);
        return false;
    }
    CloseHandle(process.hThread);
    CloseHandle(process.hProcess);
#else
    pid = getpid();
    pid_t child = fork();
    if (child < 0) {
        ec.clear();
        fs::remove_all(stage_root, ec);
        return false;
    }
    if (child == 0) {
        execl(helper.c_str(), helper.c_str(), "--apply-update", install.c_str(),
              package.c_str(), std::to_string(pid).c_str(), nullptr);
        _exit(127);
    }
#endif
    Log(install, "update check: helper launched for " + latest.tag);
    return true;
}

}  // namespace bof1r::update
