#!/usr/bin/env python3
"""Sims 4 Language Swap

Makes a language-locked copy of The Sims 4 show text in another language.
It builds ONE mod file from your own game's text files. It never changes
the game files or your saves. Delete the mod file to undo everything.

Example (Russian-locked game -> English):
    python3 sims4_language_swap.py --from ENG_US --to RUS_RU

Run with --list to see which languages your install contains.
"""
import argparse
import os
import re
import struct
import sys

STBL_TYPE = 0x220557DA
LANG_MASK = 0xFF00000000000000
NAME_RE = re.compile(r"^Strings_([A-Z]{3}_[A-Z]{2})\.package$")


def candidate_game_dirs():
    home = os.path.expanduser("~")
    dirs = [
        # macOS
        "/Applications/EA Games/The Sims 4.app",
        "/Applications/EA Games/The Sims 4 Packs",
        os.path.join(home, "Library/Application Support/Steam/steamapps/common/The Sims 4"),
        # Windows
        r"C:\Program Files\EA Games\The Sims 4",
        r"C:\Program Files (x86)\EA Games\The Sims 4",
        r"C:\Program Files\Electronic Arts\The Sims 4",
        r"C:\Program Files (x86)\Steam\steamapps\common\The Sims 4",
        r"C:\Program Files\Steam\steamapps\common\The Sims 4",
    ]
    return [d for d in dirs if os.path.isdir(d)]


def default_mods_dir():
    home = os.path.expanduser("~")
    options = [
        os.path.join(home, "Documents", "Electronic Arts", "The Sims 4", "Mods"),
        os.path.join(home, "OneDrive", "Documents", "Electronic Arts", "The Sims 4", "Mods"),
    ]
    for o in options:
        if os.path.isdir(o):
            return o
    return options[0]


def read_package(path):
    """Yield (type, group, instance, raw_bytes, mem_size, compression)."""
    with open(path, "rb") as f:
        data = f.read()
    if data[:4] != b"DBPF":
        raise ValueError("not a DBPF package: " + path)
    count = struct.unpack_from("<I", data, 36)[0]
    index_off = struct.unpack_from("<I", data, 64)[0]
    if index_off == 0:
        index_off = struct.unpack_from("<I", data, 40)[0]
    pos = index_off
    flags = struct.unpack_from("<I", data, pos)[0]
    pos += 4
    const = {}
    for bit, name in ((0, "type"), (1, "group"), (2, "inst_hi")):
        if flags & (1 << bit):
            const[name] = struct.unpack_from("<I", data, pos)[0]
            pos += 4
    out = []
    for _ in range(count):
        vals = {}
        for name in ("type", "group", "inst_hi"):
            if name in const:
                vals[name] = const[name]
            else:
                vals[name] = struct.unpack_from("<I", data, pos)[0]
                pos += 4
        inst_lo, offset, size, mem_size, comp, _u = struct.unpack_from("<IIIIHH", data, pos)
        pos += 20
        size &= 0x7FFFFFFF
        inst = (vals["inst_hi"] << 32) | inst_lo
        out.append((vals["type"], vals["group"], inst,
                    data[offset:offset + size], mem_size, comp))
    return out


def write_package(path, resources):
    body = bytearray(96)
    index = bytearray(struct.pack("<I", 0))
    for (rtype, group, inst), (raw, mem_size, comp) in resources.items():
        offset = len(body)
        body += raw
        index += struct.pack("<IIIIIIIHH", rtype, group, inst >> 32,
                             inst & 0xFFFFFFFF, offset, len(raw) | 0x80000000,
                             mem_size, comp, 1)
    index_off = len(body)
    body += index
    struct.pack_into("<4sII", body, 0, b"DBPF", 2, 1)
    struct.pack_into("<I", body, 36, len(resources))
    struct.pack_into("<I", body, 44, len(index))
    struct.pack_into("<I", body, 60, 3)
    struct.pack_into("<I", body, 64, index_off)
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    with open(path, "wb") as f:
        f.write(body)


def find_string_packages(roots):
    """Return {LANG: [paths]} with base game first, then packs in order."""
    found = {}
    for root in roots:
        for dirpath, _d, files in os.walk(root):
            for name in files:
                m = NAME_RE.match(name)
                if m:
                    found.setdefault(m.group(1), []).append(os.path.join(dirpath, name))
    for lang in found:
        found[lang].sort(key=lambda p: (os.sep + "Delta" + os.sep in p, p))
    return found


def language_byte(paths):
    for p in paths:
        for rtype, _g, inst, *_ in read_package(p):
            if rtype == STBL_TYPE:
                return inst >> 56
    return None


class SwapError(Exception):
    pass


def build_mod(langs, src, dst, out=None, log=print):
    """Build the mod file. Returns (output_path, table_count)."""
    src, dst = src.upper(), dst.upper()
    for lang in (src, dst):
        if lang not in langs:
            raise SwapError("Language %s not found in your game files." % lang)
    if src == dst:
        raise SwapError("Pick two different languages.")
    src_byte, dst_byte = language_byte(langs[src]), language_byte(langs[dst])
    if src_byte is None or dst_byte is None:
        raise SwapError("Could not read language codes from the game files.")
    log("%s (0x%02X) -> %s (0x%02X), %d source files"
        % (src, src_byte, dst, dst_byte, len(langs[src])))
    result = {}
    for p in langs[src]:
        for rtype, group, inst, raw, mem_size, comp in read_package(p):
            if rtype == STBL_TYPE and (inst >> 56) == src_byte:
                key = (rtype, group, (inst & ~LANG_MASK) | (dst_byte << 56))
                result[key] = (raw, mem_size, comp)
    out = out or os.path.join(default_mods_dir(),
                              "zzz_%s_over_%s.package" % (src, dst))
    write_package(out, result)
    return out, len(result)


def main():
    ap = argparse.ArgumentParser(description="Show Sims 4 text in another language.")
    ap.add_argument("--from", dest="src", default="ENG_US",
                    help="language to copy text FROM (default ENG_US)")
    ap.add_argument("--to", dest="dst", default=None,
                    help="language slot your game is locked to, e.g. RUS_RU")
    ap.add_argument("--game-dir", action="append",
                    help="game folder (repeatable). Auto-detected if omitted.")
    ap.add_argument("--out", help="output .package path (default: your Mods folder)")
    ap.add_argument("--list", action="store_true", help="list languages found and exit")
    if len(sys.argv) == 1:
        from sims4_gui import run_gui
        run_gui()
        return
    args = ap.parse_args()

    roots = args.game_dir or candidate_game_dirs()
    roots = [r for r in roots if os.path.isdir(r)]
    if not roots:
        sys.exit("Could not find The Sims 4. Use --game-dir \"<path to game>\".")

    langs = find_string_packages(roots)
    if args.list or not args.dst:
        print("Languages found in your install:")
        for lang in sorted(langs):
            print("  %s (%d files)" % (lang, len(langs[lang])))
        if not args.dst:
            print("\nNow run again with --to <your game's language>, e.g. --to RUS_RU")
        return

    try:
        out, count = build_mod(langs, args.src, args.dst, args.out)
    except SwapError as e:
        sys.exit(str(e))
    print("Wrote %d string tables (%.1f MB):\n%s"
          % (count, os.path.getsize(out) / 1e6, out))
    print("\nNext: in The Sims 4, Game Options > Other > enable Custom Content and Mods, then restart.")
    print("To undo: delete that one file.")


if __name__ == "__main__":
    main()
