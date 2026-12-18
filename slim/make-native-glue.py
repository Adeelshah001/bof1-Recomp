#!/usr/bin/env python3
# Pin the engine checkout. Reuse the maintained discovery, config verification and emitter.
import pathlib as p,re,sys
e,o=map(p.Path,sys.argv[1:]);o.mkdir(parents=True,exist_ok=True)
s=(e/'tools/gba_recompile/main.cpp').read_text()
a='int main(int argc, char** argv) {'
b='    // Make sure the output dir exists.'
assert s.count(a)==1 and s.count(b)==1
s=s[:s.index(b)].replace(a,'''extern int bof_emit_local_usa(const std::vector<gbarecomp::Function>&,
    const std::vector<uint8_t>&, uint32_t, const gbarecomp::Config&);
int bof_discover_usa(int argc, char** argv) {''')
s+='    return bof_emit_local_usa(funcs, rom, effective_rom_base, cfg);\n}\n'
(o/'discovery.cpp').write_text(s)
files={n:next((e/'src').rglob(n)) for n in (
    'runtime_arm_types.h','overlay_abi.h','runtime_wait_model.h','runtime_wait_inline.h','overlay_runtime_arm.h')}
seen=set()
def ctext(path):
    path=path.resolve()
    if path in seen: return ''
    seen.add(path)
    x=path.read_text().replace('#pragma once','')
    def use(m):
        k=m[1]
        if k=='stdint.h':
            return '''
#ifndef UINT32_MAX
typedef unsigned char uint8_t; typedef signed char int8_t;
typedef unsigned short uint16_t; typedef signed short int16_t;
typedef unsigned int uint32_t; typedef signed int int32_t;
typedef unsigned long long uint64_t; typedef signed long long int64_t;
#define UINT32_MAX 0xffffffffu
#endif
'''
        if (path.parent/k).is_file(): return ctext(path.parent/k)
        return ctext(files[k]) if k in files else ''
    return re.sub(r'^#include [<"]([^>"]+)[>"][^\n]*$', use, x,flags=re.M)
(o/'shim.h').write_text('''static constexpr const char local_shim[] = R"BOFC(
'''+ctext(files['overlay_runtime_arm.h'])+'\n)BOFC";\n')
