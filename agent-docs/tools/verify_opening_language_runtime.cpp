// Build with -I <patched-framework>/src/runtime and <framework>/src/gba/sha1.cpp.
#include "bof1r_opening_language.h"

#include <cassert>
#include <iterator>

int main(int argc, char** argv) {
    assert(argc == 6);
    std::ifstream file(argv[1], std::ios::binary);
    const std::vector<std::uint8_t> base((std::istreambuf_iterator<char>(file)), {});
    assert(base.size() == 0x400000);

    auto view = base;
    assert(!gbarecomp::bof1r_opening_language::apply(view, argv[3]));
    assert(view == base);
    assert(!gbarecomp::bof1r_opening_language::apply(view, std::filesystem::path{}));
    assert(view == base);

    view[0x3FF000] = 1;
    assert(!gbarecomp::bof1r_opening_language::apply(view, argv[2]));
    view[0x3FF000] = 0;
    assert(view == base);

    const auto* locale = gbarecomp::bof1r_opening_language::apply(view, argv[2]);
    assert(locale && std::string(locale) == argv[5]);
    assert(gba::sha1(view.data(), view.size()).hex() == argv[4]);
}
