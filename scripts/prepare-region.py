#!/usr/bin/env python3
"""Identify original game dumps and prepare a verified regional preview."""
import argparse
import hashlib
import json
import pathlib
import runpy
import struct
import sys
import zipfile

SIZE = 0x400000
ORIGINAL = {
    'b30533f68037b47d5439bab0182169e4a643a38d': 'usa',
    'fdc7e7b6ab680229dcd159eb4dd7d1967b9e88ee': 'eu',
    'b09dc97ab42f5e32dc6254d09b0b195295b24932': 'jp',
}
# Panel/cursor colors, item stats, two growth tables, both XP consumers, physical cap.
TABLES = {
    'eu': ([0x20B1B8, 0x20B278], [0x2E56B4, 0x2E6B34], [0x2F1028, 0x39A354],
           [0x2A9F0C, 0x399A24], 0xE8594),
    'jp': ([0x149F50, 0x14A010], [0x21D760, 0x21EBE0], [0x2290D4, 0x2B5C40],
           [0x1E1FB8, 0x2B5310], 0x84020),
}
LEGACY_EXPECTED = {
    'eu': 'a261a079b51c88459590cdd4926be1aebc20b27f',
    'jp': '30395f34276eb24fb94c569fce0543354c7bfdea',
}


# All 55 EU field/battle blocks match stock USA; all three JP A0
# banks must be handled together in their proven scene context.
EU_FIELD_PALETTE = (
    0x1A0C7C, 0x266CB4, 0x6E00,
    'a13b2eb120266be6d43768768ff4af8fe9963c415db011c53e975631c6fe5a86',
    'e4ccf07a22638f6eec4f1920883ace99b13b426c0e175125a2e10f07d4c70866',
)


# The original Thumb initializer in each region reads the same stat schema.
# Exclude the already ported Gobi row, event actors, and all localized names.
RECRUITMENT_BASE = (0x22F826, {'eu': 0x2F585E, 'jp': 0x22D90A})
RECRUITMENT_ROWS = (
    (1, 3,
     "1a207301e6c1a353f36b2316d4e45d6473bbff2ced482bb3dc4349d755878a8f",
     "7861353e907bfe799fb93416b4bf9f4de0d41de80e8c1ea32fc9da216ae83d21"),
    (5, 3,
     "6c27d81d81bfc9daa193500e14e9ebb31b0ebde6da33d65535be40325622fc18",
     "00a3049f4d64011bfe4dc50a0216eda1d1b62d63fd9146bffd05a2c15159bc13"),
)

# These JP palettes use only their verified battle or field readers.
# Keep the regional ROM bytes intact for unrelated raw event-palette readers.
JP_SCENE_PALETTES = (
    ('omni-jp-a0.palette', (
        (0x1A1E7C, 0x1A0160, 96,
         '53c8e300e98e09daa5317526254ddc4b620090a7eb667f34d7547ba7ce237cd3',
         'af16c78131cec0b1f92a5362e77887c9a26afd7728510b138a01b99a4dae9760'),
    )),
    ('omni-jp-a4.palette', (
        (0x1A1EDC, 0x1A01C0, 96,
         'ecdacc1cbcaaf117dff4ce7900a8e151e243e2439d61a8a0aa3d38e92e2f92f0',
         '4ccec37099c0caafd0df23e9e56dae435cf05adedd6f12391aa8041a5f3f1d5d'),
    )),
    ('omni-jp-scene6.palette', (
        (0x1A1F9C, 0x1A0280, 96,
         '24d2476e5bfdd1cc0e95a57cb5f69db81d574f7b27b8a5bd93f646318758577e',
         '16fa1299dd3296867045f2a1611f9217000bb06e6cb503003bc4cae931f639a2'),
    )),
    ('omni-jp-scene2.palette', (
        (0x1A721C, 0x1A5500, 32,
         'ff60bfce1251fd7627b82af661a64e40df0a6fa15b9fd511700692f7021272af',
         'c32a5480c0f35329095f5e49f2d341f15c369d055529786c1f0391265a16f0fa'),
        (0x1A40FC, 0x1A23E0, 64,
         '8226199ace4db13a19a8be5032f3033d3d6acca3bddeda809e6589aee88c02e3',
         'ade5c25c6a43d414d6a88358ca7bb2978ce04350693d60c800af032727e67c7e'),
    )),
    ('omni-jp-scene4.palette', (
        (0x1A1EDC, 0x1A01C0, 32,
         'e5ffc168ac7859ae321ec150837906abbbfe38bbe2a0911266f1addd607be93a',
         '88673881d1d8fc2706b9233f4be30233276d7add0aa3f5c16d1d8d1f921584b8'),
        (0x1A1F3C, 0x1A0220, 64,
         'a2a87d2837d24f8f338024f2f72bc0faab7b2f05e6785d54ccc1ebdb0110f95b',
         '7cd093b2f2909b3ef45928d9a8e743d300ddb8e329523769ea671f199cf0c4aa'),
    )),
    ('omni-jp-scene5.palette', (
        (0x1A1EDC, 0x1A01C0, 32,
         'e5ffc168ac7859ae321ec150837906abbbfe38bbe2a0911266f1addd607be93a',
         '88673881d1d8fc2706b9233f4be30233276d7add0aa3f5c16d1d8d1f921584b8'),
        (0x1A1F7C, 0x1A0260, 32,
         'd2fdb5e0b0fa7f37d43442dda1274c221f4838c26ba992c13950c0a294c62021',
         'bc91e2af1d2fd3cc7d2b1e44ca6487adecf24abdff4044d5d0e57548e64ef3ed'),
        (0x1A1F1C, 0x1A0200, 32,
         'ec5a4c2dd4b617a57ea3a53fa9620247b8a2ff58ea91da3b46d3d88152f802da',
         '8b082f258917d0bc7c3cc78984ce18a3fd231212de8d5745bc3da29d6e32b21d'),
    )),
    ('omni-jp-drogen-downstairs.palette', (
        (0x1A1A7C, 0x19FD60, 32,
         'cfab05ac7432765df11aa7795a0ffdd9bcbe70396180375fb0acfb80a65e4d65',
         '2238774259323a52ccf9e68073fe64e0795e075c433cfbd37f782231fe2350c1'),
        (0x1A1BBC, 0x19FEA0, 32,
         '7d040460e9d4d0496bbd86c71f559e08db254f345d3784c042ac914321918904',
         'd955aca2db7dfc48b6adec5895ccb47261b3485352e09687d92c8f1150542e73'),
        (0x1A435C, 0x1A2640, 32,
         '46d7b3cc020fa58ec4ee8161655dfbfb8d53197d6608c9568487cb869751b836',
         '7f945545cd2f82e3ef96eab11ae8f97e5b558cdf900094907ec742be39d829ea'),
        (0x1A1ADC, 0x19FDC0, 64,
         '3a99b6bbc08778705fde965d5a965f977ee262f3433a3bceee5a521a3640b933',
         'bae33f24925a6ae42e891304c963702e0695d8cb62bc85b97724e26e700d9b5d'),
        (0x1A1B3C, 0x19FE20, 32,
         'bd856c5fe8b054d5defe40bc75d79044246a3c797b4fc9d2adcd2d4c5c989f46',
         '252495c5629005246e77476c02e7198728459f789671c8b10b56462480288e01'),
        (0x1A1B1C, 0x19FE00, 32,
         '9e73815f000c852f3dfadf628751af45d26768dc6c3b54704fdedbbf4e77f6e1',
         '57c69b72dc0504c5346a2e235e2166a51789b75be70158bb207106eaec884a60'),
        # The separate three-phase fire animation reads eight bytes per phase.
        (0x1AB718, 0x1A97FC, 24,
         'a7aa69214e2015dc3a65ae4e3e1cdf4a89356678b7ce67d495c7a542801737a1',
         '28e2df38ad87788c9a11bfe6817c9f93fb04125564ed359c1d108780a5e68182'),
    )),
    ('omni-jp-opening-dragon.palette', (
        (0x0FF784, 0x1006A8, 192,
         '1dabf7dbb20600dd9fa4dee4dce7f7dc37f27c54ceef9a0fadf12222aedaec5f',
         'a7880346ad911ef094110295cb645372cb602cf1e7f9a22e2513ad2512c4b59b'),
    )),
    ('omni-jp-field-secondary-events.palette', (
        (0x1A5E9C, 0x1A4180, 32,
         'c6aa71bf9fcac0d8b0cd4f76b3750cc8b8f108c9f688f378e877625650095673',
         '1d3ecb00fb1f10ba3ad2a2830a121150e0312f24fafbb337b5f4976470b60c08'),
        (0x1A509C, 0x1A3380, 32,
         '6251d441effa77696fe612e39f8901cd2bc155b79c1c7307648cbf6a2cbc1ec1',
         'd7ee2cd0d220b2d2c5f68cbad167a604b74cc438e2153b6b3d95b73815397c0d'),
        (0x1A4EFC, 0x1A31E0, 32,
         '13e58ea4009896fa80988b702c5972dc42a0a86a0dcaab1fd06f18263301d91f',
         '5dbc740a3e4b90af07638caddd7a9d93e0008b61c3485f730c64b9a795298928'),
        (0x1A32BC, 0x1A15A0, 32,
         '1b1a8747fd3b524fe5560d77549eafcf6cd1fe5f48581779a92f9cb16b59764d',
         '7e0f8ba3728ce553d3f173671568a138d7af97f9dad32f743b02cfe8ff7f9ce3'),
        (0x1A4EFC, 0x1A31E0, 64,
         'b03abf8b4712c5fa8dd59adf62d6d9525ac69104451470f7c22757fb618aa05c',
         '027203d96682930050d99e2498042d3267594c9ab9d313d2f32de125d4fd33c1'),
        (0x1A67FC, 0x1A4AE0, 32,
         '3ce70276c4e5201ae056a9f86b441826d032631926b96e121cb47ab8c8713f3a',
         '68f60f238069779e5a1cff24df3af40e89fe2ae02b6a28b5f0daca545d82409f'),
        (0x1A4EDC, 0x1A31C0, 32,
         '381d2bf5f9c9fae3f48e0b49ef58392ff04072a25a942b968dbaabfaf80901b9',
         'ed62e8a24f9e0b889f2997db2adbb3d94e5d2efe2391cb6746a2db0a85489725'),
    )),
    ('omni-jp-overworld-default.palette', (
        (0x1A0E7C, 0x19F160, 192,
         '52d204d891e37e4ca147e023a3616af030dd4213e57449c61d8c4f00726b5cca',
         '27d0876f382e6401c40081d6186eb0e8c744f1d67e1bea4560a6d454a37e3796'),
    )),
    ('omni-jp-drogen-exterior.palette', (
        (0x1A18FC, 0x19FBE0, 32,
         'b2c2ba969495ef668ce1a92c054f250d316096aa2bb37b51d46fca5ef8d0dab0',
         '4270e0f4b7be53fafff84fd9577ec449a231827480f9bc57b5997bd7cdb8295b'),
        (0x1A149C, 0x19F780, 192,
         'b1a24bffade7ac763d0d2f053d6c6f5ac148488d0146ce57e40a75aca95f9031',
         '18fa9caf4c87cf60d5ab10672bbc113f085271fa2aad0e87189f00b96029fdca'),
    )),
    ('omni-jp-drogen-bedroom.palette', (
        (0x1A1B5C, 0x19FE40, 32,
         'ff4f5d18ab5661ff2b6185ce183a9d078dbf470962ed30568c3b72f3d652a352',
         '7bda6fa13d95c626ee87e163143233cc318f9bb78a558ad8b8585c42c77fb342'),
        (0x1A1BBC, 0x19FEA0, 64,
         'ac997243512ce1b604c49b556caa73c9a93b5ede6e3da6f038a631016e5ad28a',
         '4df549c26d8a19b035e7b09b455735f9b7420a1887472a81f33331a71d518b35'),
        (0x1A1ADC, 0x19FDC0, 64,
         '3a99b6bbc08778705fde965d5a965f977ee262f3433a3bceee5a521a3640b933',
         'bae33f24925a6ae42e891304c963702e0695d8cb62bc85b97724e26e700d9b5d'),
        (0x1A1B9C, 0x19FE80, 32,
         'aa92c18c893dfed1cff19f3599a3127f106399b6b3d7b6cae7354ceb3c805b56',
         'bf9e922ba3189515cf8abcf9a7be406a2a9504bc85dfaebeb807acdd54d7c563'),
        (0x1A1B1C, 0x19FE00, 32,
         '9e73815f000c852f3dfadf628751af45d26768dc6c3b54704fdedbbf4e77f6e1',
         '57c69b72dc0504c5346a2e235e2166a51789b75be70158bb207106eaec884a60'),
    )),
)

# These two scenes also read the same rotating four-color table directly.
JP_BATTLE_CYCLE = (
    0x1AB814, 0x1A98F8, 14,
    '5e6a1b90ad269494feb0b69c15958a8d938f270b0d0c0d75532514c64a1e1058',
    'e0e8bcf83a1d7deba5a12ead7a5dc3a06d93efad7d1c57efb9162a2c3b337fd5',
)
JP_BATTLE_CYCLE_START = {'omni-jp-scene2.palette': 88, 'omni-jp-scene4.palette': 56}


# Each regional selector reads the same 3 phases × 14 offer slots.
FLEA_MARKET = (
    0x100E74, {'eu': 0x188B88, 'jp': 0x101C60}, 84,
    '028721a27d1931de16207eff4cdc51fb83c4d0b520d5253fcade819a82baaa19',
    '75bd71058c8612d09a341bea9c9bf49ff98faf2fcbd00cc12faf6c45f820fde4',
)


EXPECTED = {
    'eu': '2c50f6a7b3bd87b7856ee6f5b643f91ca413cae0',
    'jp': '4ec645733cac3f83d8ae13a76b5de19f6b3d1bcf',
}


# Verified item classes and actor-deny fields, not item effects or text.
ARMOR_DENY_MASKS = {
    29: (0x7F, 0x37), 48: (0x3B, 0x7B), 49: (0x00, 0x40),
    50: (0x00, 0x40), 51: (0x01, 0x61), 53: (0x21, 0x61),
    54: (0x21, 0x61), 55: (0x21, 0x61), 58: (0x00, 0x40),
    62: (0x00, 0x40), 63: (0x00, 0x40), 64: (0x21, 0x61),
    83: (0x00, 0x40),
}
BOW_CLASS_ROWS = (*range(78, 83), *range(84, 89), 91)
# Soul set prices, checked against the actual unsigned buy/sell routines.
EQUIPMENT_PRICES = ({16: 40000, 58: 4135, 125: 20000}, {15: 65535})


def adjust_equipment_class(rom, armor, weapons):
    edits = [(armor + row * 16 + 12, stock, improved)
             for row, (stock, improved) in ARMOR_DENY_MASKS.items()]
    edits += [(weapons + row * 16 + 8, 0x60, 0x40) for row in BOW_CLASS_ROWS]
    if any(rom[offset] != stock for offset, stock, _ in edits):
        raise ValueError('Unexpected regional equipment classes.')
    for offset, _, improved in edits:
        rom[offset] = improved


def adjust_equipment_prices(rom, equipment):
    for base, prices in zip(equipment, EQUIPMENT_PRICES, strict=True):
        for row, price in prices.items():
            start = base + row * 16 + 9
            if int.from_bytes(rom[start:start + 2], 'little') != 108:
                raise ValueError('Unexpected stock equipment price.')
            rom[start:start + 2] = price.to_bytes(2, 'little')


# The localized fusion tables store AP at the same position in each row.
FUSION_AP = {'eu': (0x2161C2, 0x2162C2, 0x2163C2), 'jp': (0x14EE4E,)}


def adjust_fusion_ap(rom, tables):
    for first in tables:
        if tuple(rom[first + row * 16] for row in range(4)) != (10, 15, 25, 40):
            raise ValueError('Unexpected regional fusion AP costs.')
        for row, cost in enumerate((20, 10, 30)):
            rom[first + row * 16] = cost


ENEMY_TABLE = {'eu': 0x3976D0, 'jp': 0x2B2FBC}
# Row, field offset, stock bytes, exact Improved 2.2 bytes.
ENEMY_EDITS = (
    (26, 16, b"\x11", b"\x22"),
    (49, 10, b"\x03", b"\x06"),
    (49, 15, b"\x5f", b"\x7f"),
    (66, 9, b"\xa0\x0f", b"\x70\x17"),
    (66, 15, b"\x61", b"\x81"),
    (76, 10, b"\x05", b"\x0a"),
    (79, 15, b"\x32\x11\x28", b"\x46\x28\x46"),
    (81, 15, b"\x78\x64", b"\xb8\x99"),
    (88, 15, b"\x2a", b"\x54"),
    (121, 9, b"\x2c\x00", b"\xbc\x02"),
    (121, 15, b"\x20\x0f\x23", b"\x40\x40\xc3"),
)


def adjust_enemies(rom, table):
    for row, field, stock, improved in ENEMY_EDITS:
        offset = table + row * 31 + field
        end = offset + len(stock)
        if rom[offset:end] != stock:
            raise ValueError('Unexpected stock enemy record.')
        rom[offset:end] = improved


GOBI_RECORD = {'eu': 0x2F591E, 'jp': 0x22D9CA}
# Exact USA Improved 2.2 recruitment fields, not the XP threshold table.
GOBI_EDITS = (
    (0x0A, 15, 22),
    (0x0C, 90, 120), (0x0E, 90, 120),
    (0x10, 48, 30), (0x12, 48, 30),
    (0x14, 0x5C, 0x78), (0x15, 0x44, 0x69),
    (0x17, 35, 45), (0x18, 40, 50), (0x1A, 32, 25),
)


def adjust_gobi_recruitment(rom, record):
    for field, stock, improved in GOBI_EDITS:
        if rom[record + field] != stock:
            raise ValueError('Unexpected stock Gobi recruitment record.')
        rom[record + field] = improved


def identify(path):
    wanted = {}
    if path.suffix.lower() == '.zip':
        if path.stat().st_size > 32 * 1024 * 1024:
            raise ValueError('Select a ZIP containing one original Breath of Fire ROM.')
        with zipfile.ZipFile(path) as archive:
            entries = [entry for entry in archive.infolist()
                       if entry.file_size == SIZE and not entry.is_dir()]
            if len(entries) > 8:
                raise ValueError('Select a ZIP containing one original Breath of Fire ROM.')
            for entry in entries:
                with archive.open(entry) as stream:
                    data = stream.read(SIZE + 1)
                digest = hashlib.sha1(data).hexdigest()
                if digest in ORIGINAL:
                    wanted[ORIGINAL[digest]] = data
    elif path.stat().st_size == SIZE:
        data = path.read_bytes()
        digest = hashlib.sha1(data).hexdigest()
        if digest in ORIGINAL:
            wanted[ORIGINAL[digest]] = data
    if len(wanted) != 1:
        raise ValueError('Select one clean USA, Europe, or Japan Breath of Fire GBA ROM.')
    return next(iter(wanted.items()))


def regional_preview(stock, region):
    palette, equipment, growth, experience, cap = TABLES[region]
    parameters = json.loads((pathlib.Path(__file__).resolve().parents[1]
                             / 'profiles/improved-balance.json').read_text(encoding='utf-8'))
    out = bytearray(stock)

    def adjust(tables, rows, stride, field=0):
        for table, edits in zip(tables, rows, strict=True):
            for row, *delta in edits:
                start = table + row * stride + field
                for i, change in enumerate(delta):
                    out[start + i] += change

    adjust(palette, parameters['palette'], 2)
    adjust(equipment, parameters['equipment'], 16, 14)
    adjust_equipment_class(out, *equipment)
    adjust_equipment_prices(out, equipment)
    adjust_fusion_ap(out, FUSION_AP[region])
    adjust_enemies(out, ENEMY_TABLE[region])
    adjust_gobi_recruitment(out, GOBI_RECORD[region])
    adjust(growth, parameters['growth'], 7)

    xp = bytearray()
    exceptions = {(actor, level): difference
                  for actor, level, difference in parameters['xp_adjustments']}
    for actor in range(8):
        previous = 0
        for level in range(2, 100):
            start = experience[1] + (actor * 98 + level - 2) * 3
            stock_xp = int.from_bytes(stock[start:start + 3], 'little')
            value = stock_xp if level <= 10 else stock_xp * 10 // level if level <= 80 else stock_xp // 8
            value += exceptions.get((actor, level), 0)
            if value <= previous:
                raise ValueError('Invalid regional experience curve.')
            previous = value
            xp.extend(value.to_bytes(3, 'little'))
    for table in experience:
        out[table:table + len(xp)] = xp

    if int.from_bytes(stock[cap:cap + 4], 'little') != 999:
        raise ValueError('Unexpected regional damage cap.')
    out[cap:cap + 4] = (65535).to_bytes(4, 'little')
    return out



def fix_jp_level_99(rom):
    # Guard the table lookup before formatting the native seven-digit maximum.
    # The second word was a color literal; this branch reuses its identical copy.
    edits = (
        (0x6A618, '021cf2323c30017862204843013812788018410009180b4a88180378481c801800780002034302318918087800040343054a',
         '021cf2321278632a11d23c3001786220484301388018410009180a4841180b7848780002034388780004034300e0064b154a'),
        (0x6A660, 'c0450003', '7f969800'),
    )
    for offset, before, after in edits:
        old = bytes.fromhex(before)
        if rom[offset:offset + len(old)] != old:
            raise ValueError('Unexpected Japanese XP status routine.')
        rom[offset:offset + len(old)] = bytes.fromhex(after)


def project_ips_group(group, donor_offset, records):
    result = bytearray(group)
    for offset, data in records:
        lo = max(offset, donor_offset)
        hi = min(offset + len(data), donor_offset + len(group))
        if lo < hi:
            result[lo - donor_offset:hi - donor_offset] = data[lo - offset:hi - offset]
    return result


def verified_group(rom, group, records, label):
    donor, target, size, stock_hash, improved_hash = group
    data = rom[target:target + size]
    if hashlib.sha256(data).hexdigest() != stock_hash:
        raise ValueError(f'Unexpected regional {label} layout.')
    updated = project_ips_group(data, donor, records)
    if hashlib.sha256(updated).hexdigest() != improved_hash:
        raise ValueError(f'Could not reconstruct the verified Improved 2.2 {label}.')
    return updated


def jp_field_colors(rom, records, first, stop, preserved):
    stock = rom[0x19F160 + first:0x19F160 + stop]
    projected = project_ips_group(stock, 0x1A0E7C + first, records)
    # Keep locale-specific colors the USA author did not modify.
    for relative in preserved:
        i = relative - first
        projected[i:i + 2] = stock[i:i + 2]
    return projected


def jp_primary_palette(rom, records):
    first, stream, end = 0x19DD98, 0x19E250, 0x19ED24
    if hashlib.sha256(rom[first:end]).hexdigest() != "2c125ce6c9dc35cb6ddccfff031cc0490923f42c090574b5cc8939bc96f903af":
        raise ValueError("Unexpected Japanese primary palette recipes.")
    projected = jp_field_colors(rom, records, 0, 0x6740,
                                (0x14C2, 0x14E2, 0x15D8, 0x15F8, 0x2276, 0x248C, 0x248E, 0x2490,
                                 0x2492, 0x2494, 0x2976, 0x615C, 0x617A, 0x619C, 0x61E2, 0x6522, 0x6542))
    result = bytearray(len(projected))
    # All 924 original commands are reachable through the 502 normal/alternate rows.
    for tag, rel in struct.iter_unpack('<BH', rom[stream:end]):
        n = (tag & 127) * 32
        if not n or rel + n > len(result) or rel % 32:
            raise ValueError("Japanese primary palette outside verified data.")
        result[rel:rel + n] = projected[rel:rel + n]
    if hashlib.sha256(result).hexdigest() != "7152b6e929abacd875a32961817d117318aa0119144b8fd3c8f4f726850e1194":
        raise ValueError("Could not reconstruct the verified Japanese primary colors.")
    return result


def jp_recipe_colors(rom, stream, end, rows, first, projected):
    result = bytearray(len(projected))
    for row in set(rows):
        if row % 3:
            raise ValueError("Unaligned Japanese palette recipe.")
        at = stream + row
        while at + 3 <= end:
            tag, relative = struct.unpack_from('<BH', rom, at)
            i, n = relative - first, (tag & 0x7F) * 32
            if not n or i < 0 or i + n > len(result):
                raise ValueError("Japanese palette outside verified data.")
            result[i:i + n] = projected[i:i + n]
            if tag < 128:
                break
            at += 3
        else:
            raise ValueError("Truncated Japanese palette recipe.")
    return result


def jp_battle_base(rom, records, use_animation):
    # 102 is an original scripted selector; its row aliases the first B halfword.
    table, stream, end, cycles = 0x19E184, 0x19ED24, 0x19EEEC, 0x1A5F60
    if (hashlib.sha256(rom[table:table + 206]).hexdigest() != "8a1a653275ba5cd1befb73161014f26a577cb8182f46c6a3200499f6a6084acb" or
            hashlib.sha256(rom[stream:end]).hexdigest() != "a3edd3c96fbc8ad835dd9b2e0d5e7e0f538c558d5889ed4e8f73cba8ffff69c8" or
            hashlib.sha256(rom[cycles:cycles + 206]).hexdigest() != "20fca8aad6a1145ee109c024e982e2b18dbe22c27574f1352e9664c718a0b51e"):
        raise ValueError("Unexpected Japanese battle palette tables.")
    offsets = struct.unpack_from('<103H', rom, table)
    animated = struct.unpack_from('<103H', rom, cycles)
    rows = (offsets[i] for i in range(7, 103)
            if i != 89 and (animated[i] != 0xFFFF) == use_animation)
    first, kept = (0x1000, (0x1290, 0x2D4C, 0x2D6C)) if use_animation else (0x1060, (0x3FCC,))
    projected = jp_field_colors(rom, records, first, 0x6400, kept)
    return jp_recipe_colors(rom, stream, end, rows, first, projected)


def jp_battle_static_palette(rom, records):
    result = jp_battle_base(rom, records, False)
    if hashlib.sha256(result).hexdigest() != "e09fa9cf5eaaa860323f8900b573148dc8f478c04d12eb4a05f5c4f49fd28eb7":
        raise ValueError("Could not reconstruct the verified Japanese static battle colors.")
    return result


def jp_battle_animated_palette(rom, records):
    # One companion: never present a donor base with Japanese animation, or vice versa.
    base = jp_battle_base(rom, records, True)
    table, desc, pool, length = 0x1A5F60, 0x1A6460, 0x1A8C94, 0xF48
    if hashlib.sha256(rom[desc+0x579:desc+0x63F]).hexdigest() != "832c1af6de88ec63c66cceb8a1a9653b7aae9b23bc7608c84c5854f22135850a":
        raise ValueError("Unexpected Japanese battle animation descriptors.")
    colors = bytearray(length)
    projected = project_ips_group(rom[pool:pool + length], 0x1AABB0, records)
    half = lambda at: struct.unpack_from('<H', rom, at)[0]
    for scene in range(7, 103):
        row = half(table + 2 * scene)
        if scene == 89 or row == 0xFFFF:
            continue
        for slot in range(4):
            at = desc + row + 9 * slot
            if not desc + 0x579 <= at < desc + 0x63F:
                raise ValueError("Japanese battle animation row outside verified table.")
            if not rom[at]:
                break
            if at + 9 > desc + 0x63F:
                raise ValueError("Truncated Japanese battle animation row.")
            entries, phases = rom[at + 1] + 1, rom[at + 2]
            index = (half(at + 7) + 0x58E3) & 0xFFFF
            if not phases or index + 2 * phases > length:
                raise ValueError("Japanese battle phase table outside verified source.")
            for phase in range(phases):
                start = (half(pool + index + 2 * phase) + 0x58E3) & 0xFFFF
                if start & 1 or start + 2 * entries > length:
                    raise ValueError("Japanese battle colors outside verified source.")
                colors[start:start + 2 * entries] = projected[start:start + 2 * entries]
    result = base + colors
    if hashlib.sha256(result).hexdigest() != "7bd7af4d0585442b2e2bddc487f3302a012c78c155c158e43b251e99fce22c7e":
        raise ValueError("Could not reconstruct the verified Japanese animated battle colors.")
    return result


def jp_enemy_palette(rom, records):
    # Palette ownership is a pair of references: enemy → art descriptor → bank.
    # Do not pin unrelated enemy stats or replace the duplicate banks globally.
    first, stop = 0x4120, 0x6920
    ownership = bytearray()
    banks = set()
    for i in range(128):
        row = struct.unpack_from('<H', rom, 0x2B2FBC + 31 * i + 22)[0]
        if row > 279:
            raise ValueError("Unexpected Japanese enemy palette descriptor.")
        bank = struct.unpack_from('<H', rom, 0x1503B8 + 8 * row + 2)[0] if row else 0
        ownership.extend(struct.pack('<HH', row, bank))
        if row:
            banks.add(bank * 32)
    if hashlib.sha256(ownership).hexdigest() != "7f933d154b15b7cd8174a36f949d9c2382650dc1e1b6cb29309cfc447f32d2f4":
        raise ValueError("Unexpected Japanese enemy palette ownership.")
    projected = jp_field_colors(rom, records, first, stop,
                                (0x4154, 0x4382, 0x43A2, 0x4A0C, 0x4C62, 0x4CE2, 0x5358))
    colors = bytearray(stop - first)
    for relative in banks:
        i = relative - first
        colors[i:i + 32] = projected[i:i + 32]
    if hashlib.sha256(colors).hexdigest() != "867bc2c0e26c422ebf13032f9af3d6ae1169fff9305641af252603cb32ae5289":
        raise ValueError("Could not reconstruct the verified Japanese enemy colors.")
    return colors


def jp_secondary_palette(rom, records):
    # C's original map-to-recipe table owns these colors. Don't include the
    # holes or flatten Japanese colors that the USA mod author left alone.
    table, stream, stream_end = 0x21C11C, 0x21C4FC, 0x21CA60
    if hashlib.sha256(rom[table:stream_end]).hexdigest() != "88a51a08bf80baed2709148694e26ed7a9e695732d4eebc663f07dfff21ab12a":
        raise ValueError("Unexpected Japanese secondary palette recipes.")
    first, stop = 0x200, 0x6960
    projected = jp_field_colors(rom, records, first, stop,
                                (0x53C8, 0x53E8, 0x5408, 0x5558, 0x555A, 0x555C, 0x555E, 0x615C, 0x61BC))
    rows = set(struct.unpack_from('<496H', rom, table)) - {0xFFFF}
    result = jp_recipe_colors(rom, stream, stream_end, rows, first, projected)
    if hashlib.sha256(result).hexdigest() != "3da3c8265d42c499fe8d78ec4fcfe5314feb7c223f9c01c8f50b62a280352e3f":
        raise ValueError("Could not reconstruct the verified Japanese secondary colors.")
    return result


def apply_verified_group(output, group, records, label):
    _, target, size, *_ = group
    output[target:target + size] = verified_group(output, group, records, label)


def restore_improved_groups(output, region, patch_path):
    assets = runpy.run_path(str(pathlib.Path(__file__).with_name('prepare-assets.py')))
    patch = assets['verify'](patch_path.read_bytes(), assets['PATCH_SHA1'], assets['PATCH'])
    records = tuple(assets['ips_records'](patch, SIZE))
    if region == 'eu':
        apply_verified_group(output, EU_FIELD_PALETTE, records, 'field palette')
    source, destinations = RECRUITMENT_BASE
    for first, count, stock_hash, improved_hash in RECRUITMENT_ROWS:
        offset = first * 48
        group = (source + offset, destinations[region] + offset, count * 48, stock_hash, improved_hash)
        apply_verified_group(output, group, records, 'recruitment records')
    donor, targets, size, stock_hash, improved_hash = FLEA_MARKET
    apply_verified_group(output, (donor, targets[region], size, stock_hash, improved_hash),
                         records, 'flea-market offers')
    palettes = []
    if region == 'jp':
        for name, build in (('omni-jp-field-primary-v1.palette', jp_primary_palette),
                            ('omni-jp-field-secondary-v1.palette', jp_secondary_palette),
                            ('omni-jp-battle-static-v1.palette', jp_battle_static_palette),
                            ('omni-jp-battle-animated-v1.palette', jp_battle_animated_palette),
                            ('omni-jp-battle-enemy-v1.palette', jp_enemy_palette)):
            try:
                palettes.append((name, build(output, records)))
            except ValueError:
                print(f'Using original Japanese colors: {name} did not verify.', file=sys.stderr)
        for name, parts in JP_SCENE_PALETTES:
            try:
                palette = b"".join(verified_group(output, part, records, name) for part in parts)
                if (start := JP_BATTLE_CYCLE_START.get(name)) is not None:
                    colors = palette[start:start + 8]
                    if verified_group(output, JP_BATTLE_CYCLE, records, name) != colors + colors[:6]:
                        raise ValueError("Unexpected Japanese battle animation colors.")
                palettes.append((name, palette))
            except ValueError:
                print(f'Using original Japanese colors: {name} did not verify.', file=sys.stderr)
    return palettes


def write_verified(target, output):
    target.parent.mkdir(parents=True, exist_ok=True)
    try:
        with target.open('xb') as stream:
            stream.write(output)
    except FileExistsError:
        if target.is_symlink() or target.stat().st_size != len(output) or target.read_bytes() != output:
            raise ValueError(f'Existing {target.name} does not match this build. It was not changed.')


def prepare(region, stock, target, patch_path=None):
    if region not in TABLES:
        raise ValueError('Use the USA Improved setup for a USA ROM.')
    output = regional_preview(stock, region)
    if region == 'jp':
        fix_jp_level_99(output)
    if hashlib.sha1(output).hexdigest() != LEGACY_EXPECTED[region]:
        raise ValueError('Unexpected regional balance result.')
    if patch_path is None:
        prep = pathlib.Path(__file__).resolve().parents[1] / 'preparation'
        patch_path = prep / ('Breath of Fire Improved 2.2.ips' if (prep / 'private-rom-only').is_file()
                             else 'improved-2.2.bofpatch')
    if not patch_path.is_file():
        raise ValueError('The bundled Improved 2.2 patch is missing. Extract the complete release ZIP.')
    palettes = restore_improved_groups(output, region, patch_path)
    if hashlib.sha1(output).hexdigest() != EXPECTED[region]:
        raise ValueError('Unexpected regional Improved 2.2 patch result.')
    write_verified(target, output)
    for name, palette in palettes:
        try:
            write_verified(target.with_name(name), palette)
        except (OSError, ValueError):
            print(f'Could not save optional {name}; leaving files intact.', file=sys.stderr)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_subparsers(dest='mode', required=True)
    modes.add_parser('identify').add_argument('input', type=pathlib.Path)
    prep = modes.add_parser('prepare')
    prep.add_argument('input', type=pathlib.Path)
    prep.add_argument('output', type=pathlib.Path)
    extract = modes.add_parser('extract-usa')
    extract.add_argument('input', type=pathlib.Path)
    extract.add_argument('output', type=pathlib.Path)
    args = parser.parse_args()
    region, stock = identify(args.input)
    if args.mode == 'identify':
        print(region)
    elif args.mode == 'extract-usa':
        if region != 'usa':
            raise ValueError('Select a clean USA ROM.')
        write_verified(args.output, stock)
    else:
        prepare(region, stock, args.output)


if __name__ == '__main__':
    try:
        main()
    except (OSError, ValueError, RuntimeError, zipfile.BadZipFile) as error:
        sys.exit(str(error))
