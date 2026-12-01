#!/usr/bin/env python3
"""Trace #8: build battlelooks/BATTLE_CONFIG.json from the enumeration."""
import json
B = '/home/hatch/workspace/bof-drive-assessment'
E = json.load(open(f'{B}/tools/trace8/enumerate.json'))
L = json.load(open(f'{B}/tools/trace8/looks.json'))
M = json.load(open(f'{B}/assets/battle-backgrounds/battlelooks/manifest.json'))
rom = open(f'{B}/roms/bof1_improved_usa.gba', 'rb').read()
BB = 0x08000000
cfg = dict(
  generated='trace #8 (2026-12-01)',
  dma_set_fixed=[10, 11, 12, 13, 15, 16, 17, 37, 38, 39, 114, 164],
  common_blocks=[(hex(a), hex(s), n) for a, s, n in
                 [(0x6000, 0x081B2DE4, 512), (0x8000, 0x081B3A8C, 5632),
                  (0x9600, 0x081D89A4, 800), (0x9920, 0x081B53AC, 1760),
                  (0xADC0, 0x0818121C, 1600), (0xBC00, 0x0818205C, 1024)]],
  pathA_bytes=E['pathA_bytes'],
  pathB_branch=E['pathB_branch'],
  pathB_fallback_table='ROM 0x0815173C[MAP_ID*2 + (area_code != 0)]',
  scripted_bytes=E['scripted_bytes'],
  scripted_sites=E['scripted_sites'],
  dynamic_bytes=E['dynamic_bytes'],
  n_random_encounter_looks=L['n_looks'],
  looks=M,
  tier2=L['tier2'],
  bytes=E['bytes'],
  maps={m: dict(gate=v['gate'], descriptor=v['descriptor'], flag7=v['flag7'],
                palB=v['palB'], tilesB=v['tilesB'],
                pathB_bytes=sorted(set([rom[0x0815173C - BB + 2 * int(m)],
                                        rom[0x0815173C - BB + 2 * int(m) + 1]])))
        for m, v in E['maps'].items()},
)
json.dump(cfg, open(f'{B}/assets/battle-backgrounds/battlelooks/BATTLE_CONFIG.json', 'w'), indent=1)
print('BATTLE_CONFIG.json written:', len(cfg['maps']), 'maps,', len(cfg['looks']), 'looks')
