// Build with -I<prepared framework>/src/runtime and C++20.
#include "bof1r_menu_audio.h"
#include <cassert>
#include <fstream>
#include <iterator>
#include <cstdio>
int main(int argc,char**argv) {
    assert(argc == 2);
    std::ifstream file(argv[1],std::ios::binary);
    std::vector<std::uint8_t> rom(std::istreambuf_iterator<char>{file},{});
    assert(rom.size() == 4194304);
    auto a=bof1r_menu_cue(rom.data(),0,48000), b=bof1r_menu_cue(rom.data(),1,48000);
    for(const auto* p : {&a,&b}) {
        assert(!p->empty() && p->size() < 72000);
        auto hi=*std::max_element(p->begin(),p->end()), lo=*std::min_element(p->begin(),p->end());
        assert(hi>500 && lo< -500);
        std::printf("%zu samples peak=[%d,%d]\n",p->size(),int(lo),int(hi));
    }
    assert(a != b);
}
