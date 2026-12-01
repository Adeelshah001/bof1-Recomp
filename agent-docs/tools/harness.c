#include <mgba/core/core.h>
#include <mgba/core/config.h>
#include <mgba-util/vfs.h>
#include <png.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static struct mCore* core;
static uint32_t* fb;
static unsigned W, H;

static void shot(const char* path) {
    FILE* f = fopen(path, "wb"); if (!f) return;
    png_structp png = png_create_write_struct(PNG_LIBPNG_VER_STRING, 0, 0, 0);
    png_infop info = png_create_info_struct(png);
    png_init_io(png, f);
    png_set_IHDR(png, info, W, H, 8, PNG_COLOR_TYPE_RGB, PNG_INTERLACE_NONE,
                 PNG_COMPRESSION_TYPE_DEFAULT, PNG_FILTER_TYPE_DEFAULT);
    png_write_info(png, info);
    uint8_t* row = malloc(W * 3);
    for (unsigned y = 0; y < H; ++y) {
        for (unsigned x = 0; x < W; ++x) {
            uint32_t c = fb[y * W + x];
            row[x*3+0] = (c >> 16) & 0xFF; // will fix order after first shot if wrong
            row[x*3+1] = (c >> 8) & 0xFF;
            row[x*3+2] = c & 0xFF;
        }
        png_write_row(png, row);
    }
    png_write_end(png, 0); png_destroy_write_struct(&png, &info);
    free(row); fclose(f);
    printf("shot %s\n", path);
}

int main(int argc, char** argv) {
    if (argc < 3) { fprintf(stderr, "usage: harness rom script\n"); return 1; }
    struct VFile* vf = VFileOpen(argv[1], O_RDONLY);
    if (!vf) { fprintf(stderr, "no rom\n"); return 1; }
    core = mCoreFindVF(vf);
    if (!core) { fprintf(stderr, "no core\n"); return 1; }
    core->init(core);
    mCoreInitConfig(core, NULL);
    W = 240; H = 160;
    fb = calloc(W * H, 4);
    core->setVideoBuffer(core, (color_t*) fb, W);
    if (!core->loadROM(core, vf)) { fprintf(stderr, "loadROM failed\n"); return 1; }
    if (argc > 3) mCoreLoadSaveFile(core, argv[3], false);
    core->reset(core);
    FILE* s = fopen(argv[2], "r");
    char line[512];
    while (fgets(line, sizeof line, s)) {
        if (line[0] == 'F') { int frames, keys; sscanf(line + 1, "%d %d", &frames, &keys);
            core->setKeys(core, keys);
            for (int i = 0; i < frames; ++i) core->runFrame(core);
            core->setKeys(core, 0);
        } else if (line[0] == 'S') { char p[256]; sscanf(line + 1, "%255s", p); shot(p); }
        else if (line[0] == 'T') { char p[256]; sscanf(line + 1, "%255s", p);
            size_t sz = core->stateSize(core); void* buf = malloc(sz);
            if (core->saveState(core, buf)) { FILE* o = fopen(p, "wb"); fwrite(buf, 1, sz, o); fclose(o); printf("state %s\n", p); }
            free(buf);
        }
        else if (line[0] == 'L') { char p[256]; sscanf(line + 1, "%255s", p);
            FILE* o = fopen(p, "rb"); fseek(o, 0, SEEK_END); long sz = ftell(o); fseek(o, 0, SEEK_SET);
            void* buf = malloc(sz); if (fread(buf, 1, sz, o) == (size_t) sz) core->loadState(core, buf);
            fclose(o); free(buf); printf("loaded %s\n", p);
        }
        else if (line[0] == 'H') { unsigned addr; int notval, maxf; sscanf(line + 1, "%x %d %d", &addr, &notval, &maxf);
            const int dirs[4] = {16, 128, 32, 64}; int f = 0;
            while (f < maxf) {
                core->setKeys(core, dirs[(f / 55) % 4]);
                core->runFrame(core); ++f;
                if ((int) core->busRead8(core, addr) != notval) break;
            }
            core->setKeys(core, 0);
            printf("hunt stopped after %d frames, byte=%d\n", f, (int) core->busRead8(core, addr));
        }
        else if (line[0] == 'W') { unsigned addr, size, val; sscanf(line + 1, "%x %u %u", &addr, &size, &val);
            if (size == 1) core->busWrite8(core, addr, (uint8_t) val);
            else if (size == 2) core->busWrite16(core, addr, (uint16_t) val);
            else core->busWrite32(core, addr, val);
            printf("wrote %u bytes at %08X = %u\n", size, addr, val);
        }
        else if (line[0] == 'D') { unsigned addr, len; char p[256]; sscanf(line + 1, "%x %u %255s", &addr, &len, p);
            FILE* o = fopen(p, "wb");
            for (unsigned i = 0; i < len; ++i) fputc(core->busRead8(core, addr + i), o);
            fclose(o); printf("dump %s\n", p);
        }
    }
    fclose(s);
    core->deinit(core);
    return 0;
}
