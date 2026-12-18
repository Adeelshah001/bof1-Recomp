#include "local-native.h"
#include "player.h"
#include "config.h"
#include "dispatch_table_entries.h"
#include "emit_function.h"
#include "overlay_abi.h"
#include "shim.h"
#include "native-digest-anchor.h"
#include "libtcc.h"
#include <array>
#include <cstdio>
#include <cstdlib>
#include <memory>
#include <system_error>
#ifdef _WIN32
#include <io.h>
#define file_descriptor _fileno
#else
#define file_descriptor fileno
#endif

using namespace gbarecomp;
namespace gbarecomp { const GbaOverlayCallbacks* bof1r_local_callbacks(); }
extern "C" int bof_tcc_write_obj(TCCState*,int), bof_tcc_load_obj(TCCState*,int);
struct DispatchEntry { uint32_t addr; uint8_t thumb,resume; void (*fn)(); };
extern "C" {
const DispatchEntry* bof1r_local_table = nullptr;
unsigned bof1r_local_length = 0;
}
namespace {
namespace fs = std::filesystem;
struct StateFree { void operator()(TCCState* s) const { if (s) tcc_delete(s); } };
struct FileClose { void operator()(FILE* f) const { if (f) fclose(f); } };
using State = std::unique_ptr<TCCState, StateFree>;
using File = std::unique_ptr<FILE, FileClose>;
constexpr size_t group_size=24, object_cap=64*1024*1024;
static std::vector<State> states;
static std::vector<DispatchEntry> dispatch;
static fs::path native_cache, digest_path;
static std::vector<uint8_t> known_hashes;
static std::string error;
static unsigned fresh=0,warm=0;
static void (*native_progress)(int,bool)=nullptr;
#ifdef LOCAL_DIGEST_MAKER
static fs::path author_output;
#endif
[[noreturn]] void bad(const std::string& why) { throw std::runtime_error(why); }
State context(int kind) {
    State s(tcc_new());
    if (!s) bad("Could not start TinyCC");
    error.clear();
    tcc_set_error_func(s.get(), &error, [](void* p, const char* why){ *static_cast<std::string*>(p)=why; });
    tcc_set_options(s.get(), "-nostdinc -nostdlib -w");
    if (tcc_set_output_type(s.get(),kind)<0) bad("TinyCC: "+error);
    return s;
}
std::string fname(size_t n) { return "bof_fn_"+std::to_string(n); }
std::array<uint8_t,32> hash(slim::View b) {
    auto h=slim::digest(b); std::array<uint8_t,32> bytes{};
    const auto hex=[](char c){return c<='9' ? c-'0' : c-'a'+10;};
    for(size_t i=0;i<32;++i)bytes[i]=static_cast<uint8_t>(16*hex(h[i*2])+hex(h[i*2+1]));
    return bytes;
}
std::vector<uint8_t> output_obj(const std::string& code) {
    auto t=context(TCC_OUTPUT_OBJ);
    if(tcc_compile_string(t.get(),code.c_str())<0)bad("USA module compile: "+error);
    File f(tmpfile());
    if(!f || bof_tcc_write_obj(t.get(),file_descriptor(f.get()))<0)bad("Could not create local object: "+error);
    if(fseek(f.get(),0,SEEK_END))bad("Cannot size local object");
    const auto size=ftell(f.get());
    if(size<=0 || size>object_cap || fseek(f.get(),0,SEEK_SET))bad("Unexpected local object size");
    std::vector<uint8_t> out(static_cast<size_t>(size));
    if (fread(out.data(),1,out.size(),f.get())!=out.size())bad("Cannot read generated object");
    return out;
}
State link_obj(std::span<const uint8_t> bytes) {
    auto s=context(TCC_OUTPUT_MEMORY);
    File in(tmpfile());
    if(!in || fwrite(bytes.data(),1,bytes.size(),in.get())!=bytes.size() ||
       fflush(in.get()) || fseek(in.get(),0,SEEK_SET))
        bad("Cannot stage verified local object");
    if(bof_tcc_load_obj(s.get(),file_descriptor(in.get()))<0 || tcc_relocate(s.get())<0)
        bad("USA module link failed: "+error);
    auto** callbacks=static_cast<const GbaOverlayCallbacks**>(tcc_get_symbol(s.get(),"g_ovl"));
    if(!callbacks)bad("USA module has no callbacks pointer");
    *callbacks=bof1r_local_callbacks();
    return s;
}
}
int bof_emit_local_usa(const std::vector<Function>& funcs, const std::vector<uint8_t>& rom,
                       uint32_t base, const Config& cfg) {
    if(funcs.size()<1000 || funcs.size()>200000)bad("Unexpected USA discovery coverage");
    const auto gs=(funcs.size()+group_size-1)/group_size;
    std::vector<uint8_t> generated;
#ifndef LOCAL_DIGEST_MAKER
    if (known_hashes.size()!=gs*32) bad("Native digest table does not match this launcher");
#endif
    std::unordered_set<uint64_t> hooks;
    for(const auto& h:cfg.mod_function_hooks) hooks.insert((uint64_t(h.addr)<<1)|(h.mode==CpuMode::Thumb));
    std::unordered_set<uint32_t> alu;
    for(const auto& o:cfg.thumb_alu_immediate_overrides) alu.insert(o.addr);
    for(const auto& o:cfg.alu_immediate_overrides) alu.insert(o.addr);
    std::vector<void(*)()> fn(funcs.size());
    states.reserve(gs);
    for(size_t i=0;i<gs;++i) {
        const auto start=i*group_size,end=std::min(funcs.size(),start+group_size);
        const auto file=native_cache/("group-"+std::to_string(i)+".obj");
        std::vector<uint8_t> bytes;
#ifndef LOCAL_DIGEST_MAKER
        if(slim::regular(file)) try {
            bytes=slim::read(file,object_cap);
            auto h=hash(bytes);
            if(!std::equal(h.begin(),h.end(),known_hashes.begin()+i*32)) bytes.clear();
        } catch(const std::exception&) { bytes.clear(); }
#endif
        if(bytes.empty()) {
            std::string source=local_shim;
            source += "\nconst GbaOverlayCallbacks* g_ovl;\n";
            for(auto j=start;j<end;++j)
                source += "void "+fname(j)+"(void) {\n"+
                    emit_function_body_str(funcs[j],rom.data(),rom.size(),base,{},&alu,&hooks)+"\n}\n";
            bytes=output_obj(source);
            const auto h=hash(bytes);
#ifdef LOCAL_DIGEST_MAKER
            generated.insert(generated.end(),h.begin(),h.end());
#else
            if(!std::equal(h.begin(),h.end(),known_hashes.begin()+i*32))
                bad("Local USA compiler output mismatch in group "+std::to_string(i));
            slim::write(file,bytes,true);
#endif
            ++fresh;
        } else ++warm;
#ifndef LOCAL_DIGEST_MAKER
        auto object=link_obj(bytes);
        for(auto j=start;j<end;++j) {
            fn[j]=reinterpret_cast<void(*)()>(tcc_get_symbol(object.get(),fname(j).c_str()));
            if(!fn[j])bad("USA module is incomplete");
        }
        states.push_back(std::move(object));
#endif
        if (native_progress)
            native_progress(int((i+1)*100/gs), fresh>0);
    }
#ifdef LOCAL_DIGEST_MAKER
    slim::write(author_output,generated,true);
    std::fprintf(stderr,"Author-only: recorded %zu object digests\n",gs);
#else
    for(const auto& k:build_dispatch_table_entries(funcs))
        dispatch.push_back({k.addr,uint8_t(k.thumb),uint8_t(k.resume),fn[k.function_index]});
    bof1r_local_table=dispatch.data();
    bof1r_local_length=static_cast<unsigned>(dispatch.size());
    std::fprintf(stderr,"USA pregame: %zu functions, %u compiled groups, %u validated warm groups\n",
                 funcs.size(),fresh,warm);
#endif
    return 0;
}

void set_native_progress(void (*callback)(int,bool)) { native_progress=callback; }
int bof_discover_usa(int,char**);
bool prepare_usa_native(const fs::path& rom,const fs::path& cfg,const fs::path& table,const fs::path& cache) {
#ifdef LOCAL_DIGEST_MAKER
    if (const char* p=std::getenv("BOF1R_AUTHOR_DIGEST_OUTPUT");p&&*p) author_output=fs::u8path(p);
    else bad("Author-only verifier: specify digest output");
#else
    known_hashes=slim::read(table,8*1024*1024);
    if (slim::digest(known_hashes)!=local_digest_anchor) bad("USA native digest table is not the one built for this player");
#endif
    native_cache=cache/local_digest_anchor;
    slim::dir(cache);slim::dir(native_cache);
    std::array<std::string,5> args={"bof1r-aot","--rom",slim::utf(rom),"--config",slim::utf(cfg)};
    std::array<char*,5> av={args[0].data(),args[1].data(),args[2].data(),args[3].data(),args[4].data()};
    if(bof_discover_usa(int(av.size()),av.data())!=0)bad("USA cartridge discovery failed");
#ifdef LOCAL_DIGEST_MAKER
    return false;
#else
    return true;
#endif
}
