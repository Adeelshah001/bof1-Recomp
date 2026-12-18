#include "../src/sha256.h"
#include "player.h"
#include <algorithm>
#include <cerrno>
#include <cstring>
#include <miniz.h>
#include <random>
#include <sstream>
#define NOMINMAX
#include <windows.h>
namespace slim {
std::string utf(const fs::path &p) {
  auto s = p.u8string();
  return {s.begin(), s.end()};
}
static std::string str(View bytes) { return {bytes.begin(), bytes.end()}; }
std::string digest(View bytes) {
  bof1r::Sha256 h;
  h.Add(bytes.data(), bytes.size());
  return bof1r::HexDigest(h.Finish());
}
Bytes read(const fs::path &p, size_t limit) {
  std::ifstream f(p, std::ios::binary | std::ios::ate);
  auto n = f.tellg();
  if (n < 0 || uint64_t(n) > limit)
    fail("Missing or oversized file: " + utf(p));
  Bytes b(static_cast<size_t>(n));
  f.seekg(0);
  if (n && !f.read(reinterpret_cast<char *>(b.data()), n))
    fail("Short read: " + utf(p));
  return b;
}
std::string line(const fs::path &p) {
  auto s = str(read(p, 65536));
  while (!s.empty() && (s.back() == '\n' || s.back() == '\r'))
    s.pop_back();
  if (s.empty() || s.find_first_of("\r\n") != s.npos || s.find('\0') != s.npos)
    fail("Invalid saved path or version");
  return s;
}
bool regular(const fs::path &p) {
  std::error_code e;
  return fs::is_regular_file(fs::symlink_status(p, e));
}
void dir(const fs::path &p) {
  if (!fs::exists(fs::symlink_status(p)))
    fs::create_directory(p);
  if (!fs::is_directory(fs::symlink_status(p)))
    fail("Not a regular directory: " + utf(p));
}
void write(const fs::path &p, View b, bool replace) {
  if (fs::exists(fs::symlink_status(p))) {
    if (!regular(p))
      fail("Not a regular file: " + utf(p));
    if (!replace) {
      if (read(p, b.size()) != Bytes(b.begin(), b.end()))
        fail("Refusing to overwrite " + utf(p));
      return;
    }
  }
  auto temp = p.parent_path() /
              (".bof1r-" + std::to_string(std::random_device{}()) + ".part");
  auto h = CreateFileW(temp.c_str(), GENERIC_WRITE, 0, nullptr, CREATE_NEW,
                       FILE_ATTRIBUTE_NORMAL, nullptr);
  if (h == INVALID_HANDLE_VALUE)
    fail("Cannot create staging file");
  DWORD n = 0;
  bool ok = WriteFile(h, b.data(), DWORD(b.size()), &n, nullptr) &&
            n == b.size() && FlushFileBuffers(h);
  CloseHandle(h);
  if (!ok || !MoveFileExW(temp.c_str(), p.c_str(),
                          (replace ? MOVEFILE_REPLACE_EXISTING : 0) |
                              MOVEFILE_WRITE_THROUGH)) {
    DeleteFileW(temp.c_str());
    fail("Cannot activate " + utf(p));
  }
}
void writet(const fs::path &p, const std::string &s, bool r) {
  write(p, {reinterpret_cast<const uint8_t *>(s.data()), s.size()}, r);
}
namespace {
struct Archive {
  mz_zip_archive z{};
  explicit Archive(View bytes) {
    if (!mz_zip_reader_init_mem(&z, bytes.data(), bytes.size(), 0))
      fail("Invalid ZIP");
  }
  ~Archive() { mz_zip_reader_end(&z); }
  auto count() { return mz_zip_reader_get_num_files(&z); }
  auto stat(unsigned i) {
    mz_zip_archive_file_stat st{};
    if (!mz_zip_reader_file_stat(&z, i, &st) || st.m_is_encrypted ||
        ((st.m_external_attr >> 16) & 0170000) == 0120000)
      fail("Invalid ZIP member");
    return st;
  }
  Bytes inflate(unsigned i, size_t n) {
    Bytes b(n);
    if (!mz_zip_reader_extract_to_mem(&z, i, b.data(), n, 0))
      fail("ZIP member CRC or size mismatch");
    return b;
  }
};
struct ID {
  const char *r, *stock, *patched, *name;
};
constexpr ID ids[] = {
    {"usa", "3289aec193497c86c3c769b42c1024a1d491d48f15b90fcb58910dca0a79647a",
     "a739e7788b84aa10e87fdc1812d6fd98baad36f01ef733d239627ae59b0579a0",
     "bof1_improved_usa.gba"},
};
struct Cursor {
  View b;
  size_t p = 0;
  View take(size_t n) {
    if (p > b.size() || n > b.size() - p)
      fail("Truncated patch");
    auto v = b.subspan(p, n);
    p += n;
    return v;
  }
  uint32_t le(unsigned n) {
    uint32_t v = 0;
    auto s = take(n);
    for (unsigned i = 0; i < n; i++)
      v |= uint32_t(s[i]) << (8 * i);
    return v;
  }
  uint32_t be(unsigned n) {
    uint32_t v = 0;
    for (auto x : take(n))
      v = (v << 8) | x;
    return v;
  }
};
bool fits(size_t at, size_t n, size_t max) {
  return at <= max && n <= max - at;
}
} // namespace
Rom identify(const fs::path &p) {
  auto b = read(p, 32 * MiB);
  Rom out;
  auto test = [&](Bytes v) {
    if (v.size() != 4 * MiB)
      return;
    auto h = digest(v);
    for (auto &id : ids)
      if (h == id.stock) {
        if (!out.region.empty())
          fail("Choose a ZIP with a single verified ROM");
        out = {id.r, std::move(v)};
      }
  };
  if (b.size() >= 4 && b[0] == 'P' && b[1] == 'K') {
    Archive z(b);
    if (z.count() > 4096)
      fail("Too many ZIP entries");
    int slots = 0;
    for (unsigned i = 0; i < z.count(); ++i) {
      auto st = z.stat(i);
      if (!st.m_is_directory && st.m_uncomp_size == 4 * MiB) {
        if (++slots > 8)
          fail("Too many candidate ROMs");
        test(z.inflate(i, 4 * MiB));
      }
    }
  } else
    test(std::move(b));
  if (out.region.empty())
    fail("Choose a verified clean USA Breath of Fire ROM.");
  return out;
}
Files prepare(const Rom &r, const fs::path &d) {
  const ID *id = nullptr;
  for (auto &x : ids)
    if (x.r == r.region)
      id = &x;
  if (!id)
    fail("Unknown profile");
  Files out;
  auto stock = r.bytes;
    auto raw = read(d / "usa.ips", MiB);
    if (digest(raw) !=
        "12c1d3abb2fe33564dffce596ab95e62b2252223af7ec65e47ce1a7cfd3225b0")
      fail("Wrong Improved 2.2 IPS");
    Cursor c{raw};
    if (str(c.take(5)) != "PATCH")
      fail("Invalid IPS");
    for (;;) {
      auto at = c.be(3);
      if (at == 0x454f46 && c.p == raw.size())
        break;
      auto n = c.be(2);
      if (n) {
        if (!fits(at, n, stock.size()))
          fail("IPS outside ROM");
        auto v = c.take(n);
        std::copy(v.begin(), v.end(), stock.begin() + at);
      } else {
        n = c.be(2);
        if (!n || !fits(at, n, stock.size()))
          fail("Invalid IPS fill");
        std::fill_n(stock.begin() + at, n, c.le(1));
      }
    }
    out[id->name] = std::move(stock);
  if (!out.contains(id->name) || digest(out.at(id->name)) != id->patched)
    fail("Patched ROM hash mismatch");
  return out;
}
std::set<std::string> required() {
  std::set<std::string> s = {bin(), "VERSION", "README.txt", "data/NOTICES.txt",
      "data/base.ini", "data/usa.toml", "data/usa.ips", "data/open-gba-bios.bin",
      "data/native-digests.bin"};
  s.insert("SDL2.dll");
  s.insert("libtcc.dll");
  return s;
}
bool allowed(std::string_view s) {
  return required().contains(std::string(s)) || s == "SHA256SUMS.txt";
}
std::map<std::string, std::string> sums(View v, bool outer) {
  std::map<std::string, std::string> out;
  std::istringstream f(str(v));
  std::string s;
  while (std::getline(f, s)) {
    if (s.ends_with('\r'))
      s.pop_back();
    if (s.size() < 67 || s.substr(64, 2) != "  " ||
        s.substr(0, 64).find_first_not_of("abcdef0123456789") != s.npos)
      fail("Invalid SHA256SUMS");
    auto n = s.substr(66);
    if (outer && n.starts_with("./"))
      n.erase(0, 2);
    if (outer ? (n.size() > 180 ||
                 n.find_first_not_of("abcdefghijklmnopqrstuvwxyzABCDEFGHIJKLMNO"
                                     "PQRSTUVWXYZ0123456789.-_") != n.npos)
              : !allowed(n) || n == "SHA256SUMS.txt")
      fail("Unexpected manifest entry");
    if (!out.emplace(n, s.substr(0, 64)).second)
      fail("Duplicate manifest entry");
  }
  if (out.empty())
    fail("Empty manifest");
  return out;
}
void validate(const fs::path &d, bool binary) {
  auto m = sums(read(d / "SHA256SUMS.txt", 65536));
  if (m.size() != required().size() ||
      !fs::is_directory(fs::symlink_status(d / "data")))
    fail("Incomplete player package");
  for (auto &n : required()) {
    if (!m.contains(n) || !regular(d / n) ||
        ((binary || n != bin()) && digest(read(d / n, 384 * MiB)) != m.at(n)))
      fail("Bad or missing package file: " + n);
  }
  if (!version(line(d / "VERSION")) ||
      digest(read(d / "data/open-gba-bios.bin", 16384)) !=
          "61af6e8c2db6cf24aa6924e8133f6a50833158fca33ff08ea5e11e1a06e132f2")
    fail("Unknown player version or open BIOS");
}
bool version(const std::string &s) {
  if (s.size() < 2 || s.size() > 20 || s.front() != 'v')
    return false;
  std::string_view rest(s);
  rest.remove_prefix(1);
  for (int part = 0; part < 3; ++part) {
    auto dot = rest.find('.');
    auto value = rest.substr(0, dot);
    if (value.empty() || value.size() > 5 ||
        (value.size() > 1 && value.front() == '0') ||
        value.find_first_not_of("0123456789") != value.npos)
      return false;
    if (dot == rest.npos)
      return true;
    rest.remove_prefix(dot + 1);
  }
  return false;
}
fs::path install_root(const fs::path &app) { return app; }
fs::path active(const fs::path &root) { return root; }
} // namespace slim
