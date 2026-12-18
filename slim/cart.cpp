#include <cstdint>
#include <stdexcept>
#include <string_view>
#include <vector>
namespace bof1r::mixer::detail { uint32_t kTemplates[3][6] = {}; }
int bof1r_cart_region = 0;
int bof_run_usa(int, char **);
int run_cart(std::string_view r, int argc, char **argv, const std::vector<uint8_t> &rom) {
  if (r != "usa" || rom.size() < 0x319054 + 72) throw std::runtime_error("Not a verified USA cartridge");
  for (unsigned group=0; group<3; ++group)
    for (unsigned word=0; word<6; ++word)
      for (unsigned b=0; b<4; ++b)
        bof1r::mixer::detail::kTemplates[group][word] |=
            uint32_t(rom[0x319054 + group*24 + word*4 + b]) << (8*b);
  return bof_run_usa(argc, argv);
}
