#!/usr/bin/env python3
"""Generate the 'Balanced Extended LOD' pure-RomFS mod from your own TotK Recomp romfs.bin.

Contains ZERO Nintendo game assets: reads romfs/index.json and romfs/romfs.bin from the
player's local TotK Recomp installation, patches DisplayRadius / LoadRadius floats in-place
inside RSDB/ActorInfo.Product.*.rstbl.byml.zs, and writes mods/Balanced Extended LOD/.

Usage (from your TotK Recomp install folder, using bundled Python 3.14):
    build-kit\\python\\python.exe generate_balanced_lod.py
    build-kit\\python\\python.exe generate_balanced_lod.py --dir "C:\\path\\to\\TotK"
"""

import argparse
import json
import struct
import sys
from pathlib import Path

try:
    from compression import zstd
except ImportError:
    sys.exit("error: requires Python 3.14+ (use build-kit\\python\\python.exe)")


TARGET_CATEGORIES = {"MapStatic", "ObjectGeneral", "MapMerged", "ObjectStatic"}

PRESETS = {
    "balanced": {
        "name": "Balanced Extended LOD",
        "profile": "Stable 30+ fps & 6 GB VRAM (no upscaler / astc_bc = 0)",
        "load_pad": 100.0,
        "curve_desc": (
            "-   40 ..  160 m : +30%\n"
            "-  160 ..  350 m : +30% -> +22%\n"
            "-  350 ..  650 m : +22% -> +12%\n"
            "-  650 .. 1000 m : +12% ->  +0%\n"
            "- <40 m or >=1000 m : Untouched"
        ),
    },
    "switch2": {
        "name": "Switch 2 Extended LOD",
        "profile": "Nintendo Switch 2 Edition-style draw distance (6 GB VRAM / 30+ fps safe)",
        "load_pad": 120.0,
        "curve_desc": (
            "-   20 ..   40 m : +40% (small shrubs, flowers, village props)\n"
            "-   40 ..  180 m : +55% (3D trees, foliage, rocks, ruins)\n"
            "-  180 ..  400 m : +55% -> +38%\n"
            "-  400 ..  750 m : +38% -> +18%\n"
            "-  750 .. 1200 m : +18% ->  +0%\n"
            "- <20 m or >=1200 m : Untouched"
        ),
    },
}

README_TEXT = """\
{mod_name} (Pure RomFS Mod - Generated Locally)
==========================================================

Target hardware profile: {profile}
Modified RomFS file:
  romfs/{actor_info_rel}

What this mod changes ({patched_count:,} visual world actors out of {total_count:,}):
- Only modifies actors with an actual 3D model (FmdbName + ModelProjectName) in
  static/scenery/foliage/architecture categories:
    * MapStatic      : cliffs, ruins, bridges, buildings, towns, Sky/Depths structures
    * ObjectGeneral  : 3D trees, bushes, plants, flowers, rocks, village scenery
    * MapMerged      : merged cave entrances, prefabs, united structures
    * ObjectStatic   : static lamps, torches, village/ruin props

Tapered DisplayRadius curve (LoadRadius always kept at DisplayRadius + {load_pad:.0f} m):
{curve_desc}

Safety guarantees:
- Enemies, NPCs, Animals, BGM/Triggers, Caves, Items, Weapons, AirWalls, and
  interactive contraptions are 100% untouched (CalcRadius untouched).
- Near/_Far actor pairs are clamped to stay at least 30 m below Far DisplayRadius
  so near/far LOD swaps never overlap or z-fight.
- In-place BYML v7 float patch (exact vanilla uncompressed size).
- Toggle on/off anytime from F1 -> Mods.
"""


def parse_sarc(data: bytes) -> dict[str, bytes]:
    if data[:4] != b"SARC":
        raise ValueError("Not a SARC archive")
    hdr_len, _bom, _fsize, data_off = struct.unpack_from("<HHII", data, 4)
    if data[hdr_len : hdr_len + 4] != b"SFAT":
        raise ValueError("Missing SFAT header")
    sfat_hdr, node_cnt, _hash_key = struct.unpack_from("<HHI", data, hdr_len + 4)
    sfnt_off = hdr_len + sfat_hdr + node_cnt * 16
    if data[sfnt_off : sfnt_off + 4] != b"SFNT":
        raise ValueError("Missing SFNT header")
    sfnt_hdr = struct.unpack_from("<H", data, sfnt_off + 4)[0]
    names_off = sfnt_off + sfnt_hdr
    out: dict[str, bytes] = {}
    for i in range(node_cnt):
        o = hdr_len + sfat_hdr + i * 16
        _nhash, attr, start, end = struct.unpack_from("<IIII", data, o)
        noff = (attr & 0xFFFFFF) * 4
        nend = data.index(b"\0", names_off + noff)
        out[data[names_off + noff : nend].decode("utf-8")] = data[data_off + start : data_off + end]
    return out


def read_u24(buf: bytes | bytearray, off: int) -> int:
    return buf[off] | (buf[off + 1] << 8) | (buf[off + 2] << 16)


def parse_string_table(buf: bytes | bytearray, table_off: int) -> list[str]:
    if not table_off or buf[table_off] != 0xC2:
        raise ValueError("Expected BYML string table (0xC2)")
    count = read_u24(buf, table_off + 1)
    offs = struct.unpack_from(f"<{count + 1}I", buf, table_off + 4)
    return [buf[table_off + offs[i] : table_off + offs[i + 1] - 1].decode("utf-8", errors="replace") for i in range(count)]


def tapered_display_radius(r: float, preset: str = "balanced") -> float:
    if preset == "switch2":
        if r < 20.0 or r >= 1200.0:
            return r
        if r < 40.0:
            scale = 1.40
        elif r < 180.0:
            scale = 1.55
        elif r < 400.0:
            t = (r - 180.0) / (400.0 - 180.0)
            scale = 1.55 - 0.17 * t
        elif r < 750.0:
            t = (r - 400.0) / (750.0 - 400.0)
            scale = 1.38 - 0.20 * t
        else:
            t = (r - 750.0) / (1200.0 - 750.0)
            scale = 1.18 - 0.18 * t
        return r * scale

    if r < 40.0 or r >= 1000.0:
        return r
    if r < 160.0:
        scale = 1.30
    elif r < 350.0:
        t = (r - 160.0) / (350.0 - 160.0)
        scale = 1.30 - 0.08 * t
    elif r < 650.0:
        t = (r - 350.0) / (650.0 - 350.0)
        scale = 1.22 - 0.10 * t
    else:
        t = (r - 650.0) / (1000.0 - 650.0)
        scale = 1.12 - 0.12 * t
    return r * scale


def patch_actor_info_byml(raw: bytes, preset: str = "balanced") -> tuple[bytes, int, int]:
    load_pad = PRESETS[preset]["load_pad"]
    buf = bytearray(raw)
    if buf[:2] != b"YB":
        raise ValueError("Expected little-endian BYML ('YB')")
    _ver, hash_key_off, str_tbl_off, root_off = struct.unpack_from("<HIII", buf, 2)
    keys = parse_string_table(buf, hash_key_off)
    strs = parse_string_table(buf, str_tbl_off)

    if buf[root_off] != 0xC0:
        raise ValueError("Expected root BYML array (0xC0)")
    n_actors = read_u24(buf, root_off + 1)
    types_off = root_off + 4
    vals_off = (types_off + n_actors + 3) & ~3

    # Map needed key indices once
    k_row = keys.index("__RowId")
    k_cat = keys.index("Category")
    k_fmdb = keys.index("FmdbName")
    k_mproj = keys.index("ModelProjectName")
    k_disp = keys.index("DisplayRadius")
    k_load = keys.index("LoadRadius")

    actors = []
    far_disp: dict[str, float] = {}

    for idx in range(n_actors):
        if buf[types_off + idx] != 0xC1:
            continue
        dict_off = struct.unpack_from("<I", buf, vals_off + idx * 4)[0]
        if buf[dict_off] != 0xC1:
            continue
        n_ent = read_u24(buf, dict_off + 1)
        row_id = cat = fmdb = mproj = ""
        disp_off = load_off = 0
        disp_val = load_val = 0.0
        pos = dict_off + 4
        for _ in range(n_ent):
            k_idx = read_u24(buf, pos)
            vtype = buf[pos + 3]
            v_off = pos + 4
            if k_idx == k_row and vtype == 0xA0:
                row_id = strs[struct.unpack_from("<I", buf, v_off)[0]]
            elif k_idx == k_cat and vtype == 0xA0:
                cat = strs[struct.unpack_from("<I", buf, v_off)[0]]
            elif k_idx == k_fmdb and vtype == 0xA0:
                fmdb = strs[struct.unpack_from("<I", buf, v_off)[0]]
            elif k_idx == k_mproj and vtype == 0xA0:
                mproj = strs[struct.unpack_from("<I", buf, v_off)[0]]
            elif k_idx == k_disp and vtype == 0xD2:
                disp_off = v_off
                disp_val = struct.unpack_from("<f", buf, v_off)[0]
            elif k_idx == k_load and vtype == 0xD2:
                load_off = v_off
                load_val = struct.unpack_from("<f", buf, v_off)[0]
            pos += 8

        if row_id.endswith("_Far") and disp_off:
            new_far = tapered_display_radius(disp_val, preset) if (cat in TARGET_CATEGORIES and fmdb and mproj) else disp_val
            far_disp[row_id[:-4]] = new_far

        actors.append((row_id, cat, fmdb, mproj, disp_off, disp_val, load_off, load_val))

    patched = 0
    for row_id, cat, fmdb, mproj, disp_off, disp_val, load_off, load_val in actors:
        if cat not in TARGET_CATEGORIES or not fmdb or not mproj or not disp_off:
            continue
        new_disp = tapered_display_radius(disp_val, preset)
        if not row_id.endswith("_Far") and row_id in far_disp:
            cap = far_disp[row_id] - 30.0
            if cap > disp_val and new_disp > cap:
                new_disp = cap
            elif cap <= disp_val:
                new_disp = disp_val
        if new_disp <= disp_val + 1e-4:
            continue
        struct.pack_into("<f", buf, disp_off, new_disp)
        if load_off:
            new_load = max(load_val, new_disp + load_pad)
            struct.pack_into("<f", buf, load_off, new_load)
        patched += 1

    return bytes(buf), patched, n_actors


def find_game_dir(arg_dir: str | None) -> Path:
    candidates = []
    if arg_dir:
        candidates.append(Path(arg_dir))
    candidates.extend([Path.cwd(), Path(__file__).resolve().parent, Path(__file__).resolve().parent.parent])
    for c in candidates:
        if (c / "romfs" / "index.json").is_file() and (c / "romfs" / "romfs.bin").is_file():
            return c
    raise FileNotFoundError("Could not find romfs/index.json & romfs/romfs.bin. Pass --dir <TotK install folder>.")


def main() -> int:
    ap = argparse.ArgumentParser(description="Generate an Extended LOD RomFS mod from local romfs.bin.")
    ap.add_argument("--dir", help="TotK Recomp install directory (default: auto-detect)")
    ap.add_argument("--preset", choices=sorted(PRESETS), default="balanced", help="LOD curve preset (balanced or switch2)")
    ap.add_argument("--out", help="Output mod directory (default: <dir>/mods/<preset name>)")
    args = ap.parse_args()

    meta = PRESETS[args.preset]
    game_dir = find_game_dir(args.dir)
    out_dir = Path(args.out) if args.out else (game_dir / "mods" / meta["name"])
    print(f"Preset      : {args.preset} ({meta['name']})")
    print(f"Game folder : {game_dir}")
    print(f"Output mod  : {out_dir}")

    idx = json.loads((game_dir / "romfs" / "index.json").read_text(encoding="utf-8"))
    by_path = {e["path"]: (e["offset"], e["size"]) for e in idx["files"]}

    actor_candidates = sorted(p for p in by_path if p.startswith("RSDB/ActorInfo.Product.") and p.endswith(".rstbl.byml.zs"))
    if not actor_candidates:
        sys.exit("error: RSDB/ActorInfo.Product.*.rstbl.byml.zs not found in romfs/index.json")
    actor_rel = actor_candidates[-1]
    print(f"Target file : {actor_rel}")

    with open(game_dir / "romfs" / "romfs.bin", "rb") as rf:
        def read_romfs(p: str) -> bytes:
            off, sz = by_path[p]
            rf.seek(off)
            return rf.read(sz)

        sarc = zstd.decompress(read_romfs("Pack/ZsDic.pack.zs"))
        dics = parse_sarc(sarc)
        zs_dic = zstd.ZstdDict(dics["zs.zsdic"])
        vanilla_byml = zstd.decompress(read_romfs(actor_rel), zstd_dict=zs_dic)

    patched_byml, patched_cnt, total_cnt = patch_actor_info_byml(vanilla_byml, preset=args.preset)
    assert len(patched_byml) == len(vanilla_byml), "Uncompressed size mismatch"

    compressed = zstd.compress(patched_byml, level=15, zstd_dict=zs_dic)
    dest_file = out_dir / "romfs" / actor_rel
    dest_file.parent.mkdir(parents=True, exist_ok=True)
    dest_file.write_bytes(compressed)
    (out_dir / "README.txt").write_text(
        README_TEXT.format(
            mod_name=meta["name"],
            profile=meta["profile"],
            actor_info_rel=actor_rel,
            patched_count=patched_cnt,
            total_count=total_cnt,
            load_pad=meta["load_pad"],
            curve_desc=meta["curve_desc"],
        ),
        encoding="utf-8",
    )

    print(f"Patched {patched_cnt:,} / {total_cnt:,} actors -> {dest_file} ({len(compressed):,} bytes)")
    print(f"Done! Enable '{meta['name']}' in F1 -> Mods.")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
