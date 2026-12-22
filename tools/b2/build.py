"""Build an English Bistro 2 (Challenge the World, EXE v2.1.0.0) game folder.

  base : clean folder made by tools/b2/prepare.py
  out  : new folder (must not exist)
  text : translation/b2/scripts*.tsv and exe*.tsv  (id, sha1, en)

  --pseudo   replace EVERY unit with an ASCII tag (coverage test)
  --dump-exe <out.tsv>   only write the EXE units (id, sha1, source) and stop

Rules: English must be ASCII. A translation whose sha1 no longer matches the source is an error.
Run with the analysis venv (pefile):  python -I tools/b2/build.py <base> <out> [--portable] [--pseudo]
"""
import csv
import glob
import hashlib
import os
import re
import shutil
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "exe"))
sys.path.insert(0, HERE)
import resfmt  # noqa: E402
import pepatch  # noqa: E402
import dlgfit  # noqa: E402
import units  # noqa: E402
import images  # noqa: E402  (tools/b2/images.py: pictures, recipes in translation/b2/images.py)
import currency  # noqa: E402  (tools/b2/currency.py: money reads like the yen sign + 1,234)
import display  # noqa: E402  (tools/b2/display.py: window, full screen, scaling, frame timing; from Bistro 1)
import samples  # noqa: E402  (tools/b2/samples.py: sample restaurants)

EXE = "bistro2.exe"
EXE_SHA256 = "57985e333cf52480cdad3a93bc73317bce14bec965a083fc7470c569f1d7d3e0"  # Wayi update v2.1.0.0
DIALOG_FACE, DIALOG_PT = "Segoe UI", 9
dlgfit.set_font(DIALOG_FACE, DIALOG_PT)
# Bistro 2 dialog geometry (dlgfit widens static labels only; buttons/checkboxes fixed here; dialog gallery
# work/b2/gallery3/fit.txt, Segoe UI 9)
dlgfit.OVERRIDES.update({
    "D130": {10: {"cx": 40}},                                   # Floor Layout 'Item:' label
    "D134": {5: {"x": 260, "cx": 22}, 10: {"x": 260, "cx": 22}},  # Change Exterior 'Build' buttons
    "D137": {24: {"x": 144, "cx": 30}},                         # Equipment 'Remove'
    "D156": {5: {"cx": 34}},                                    # new game 'Female' radio
    # Event picture / timed message boxes had empty title bars
    "D100": {1: {"title": "Copyright (C) 1999\rPRIME System Development Co., Ltd."}},  # original said 'co., ltd.'
    "D162": {"dialog": {"title": "The Bistro 2"}}, "D172": {"dialog": {"title": "The Bistro 2"}},
    "D191": {"dialog": {"title": "The Bistro 2"}},
    # General Settings: Day Off / Background Music combos clipped 'Wednesday' and 'Dream Bistro'
    "D133": {14: {"cx": 62}, 15: {"cx": 54}, 0: {"cx": 70}, 16: {"cx": 60}},
    # Opening: date reads '1/1 (Mon) Rain' instead of '1  /  1  d  (Mon) Rain' (the day unit is blank in translation)
    "D170": {2: {"x": 47, "cx": 12, "style": 0x50020002}, 3: {"x": 60, "cx": 4}, 4: {"x": 64, "cx": 10},
             5: {"x": 74, "cx": 2}, 6: {"x": 77, "cx": 87}},
})
# Boxes the game fills with names at run time (the generic pass can't see them). A static that is too narrow wraps and
# shows only the first words ("Herb-Roasted" for "Herb-Roasted Sea Bass"). Widest English names in dlu: dish 84, guest
# type 64, staff 67, item 72. Each (x, dx) pair opens dx dlu of space at x: boxes that cross x grow, the rest moves right.
STRETCH = {
    "D139": [(244, 35), (130, 90)],  # Today's Data: dishes; wider chart (patch_chart)
    "D185": [(244, 35), (130, 90)],  # Yesterday's Data
    "D133": [(152, 20)],             # General Settings: room for the music list
    "D140": [(245, 35), (136, 22)],  # This Month's Data: dishes, guest types
    "D141": [(211, 20), (71, 22)],   # Overall Data
    "D142": [(222, 7)],              # Popularity: guest types
    "D143": [(279, 17)],             # Monthly Report: dishes
    "D175": [(318, 15)],
    "D171": [(266, 39)],             # Closing: dishes
    "D145": [(104, 30)],             # Dish Settings: dish name, cook list
    "D178": [(170, 14)],             # Local Magazine Ranking: restaurant names up to 26 letters
    "D179": [(170, 14)],             # City Magazine Ranking
}
NAME_FIT = {
    "D133": {0: {"cx": 90}, 16: {"cx": 80}},                    # music list
    "D137": {17: {"cx": 48}, 24: {"x": 142, "cx": 32}, 20: {"y": 119, "cy": 12}, 21: {"y": 152, "cy": 12},
             22: {"y": 119, "cy": 12}, 23: {"y": 151, "cy": 12}},   # Guard Service, Remove, Buy
    "D149": {12: {"x": 200}, 24: {"x": 212}, 25: {"x": 226, "cx": 16}},   # '3 yrs 4 mo'
    "D150": {23: {"x": 205}, 24: {"x": 217}, 25: {"x": 231, "cx": 16}},
    # Cleaning Status: 'Every [h] h [mm] min' (spin limits 23 and 59 at 0x418CBF/0x418CDD); roster list wider (its one
    # column is the list's width minus the scroll bar, 0x418E29); gauge end labels were developer English 'OH NO!!'
    "D153": {21: {"x": 115, "cx": 21}, 19: {"x": 115, "cx": 70},
             1: {"x": 128, "cx": 88}, 16: {"x": 220},
             17: {"x": 166, "cx": 8}, 18: {"x": 220, "cx": 20},  # spins sit inside their edits
             11: {"x": 89, "cx": 27, "style": 0x50020002, "title": "Filthy"},
             15: {"x": 90, "cx": 27, "style": 0x50020002, "title": "Filthy"},
             6: {"x": 220, "cx": 56}, 7: {"x": 220, "cx": 56}},
    # Dish Settings: 'Type' under 'Name', right column labels at 138
    "D145": {4: {"x": 80, "cx": 40}, 18: {"x": 138},
             29: {"x": 138, "cx": 58}, 32: {"x": 138}, 34: {"x": 138}, 12: {"cx": 82}, 5: {"cx": 60}},  # cook list
    "D169": {2: {"y": 85, "cx": 30, "cy": 10}, 3: {"x": 36, "y": 85, "cy": 10}, 9: {"x": 36, "y": 61}},  # Guest Status rows
    "D143": {1: {"x": 11, "cx": 28}, 0: {"x": 40, "cx": 12, "style": 0x50020000}},   # 'Month 1'
    "D175": {2: {"x": 11, "cx": 28}, 1: {"x": 40, "cx": 12, "style": 0x50020000}},
    "D182": {10: {"cx": 38}, 32: {"cx": 38}},                   # Expenses
    "D183": {10: {"cx": 38}, 32: {"cx": 38}},
    "D171": {29: {"cx": 222}, 5: {"x": 58, "cx": 50}, 11: {"x": 109, "cx": 83}},                                  # Closing notes use the new space
    "D130": {4: {"cx": 86}, 8: {"cx": 84}, 11: {"cx": 84}},     # Floor Layout: waiter list, type, item
    "D148": {i: {"x": x, "cx": 70} for i, x in zip(range(1, 9), (1, 71, 144, 219) * 2)},  # Staff List names
}


def stretch(d, ident, log):
    for x, dx in STRETCH.get(ident, ()):
        for it in d.items:
            button = it.cls == 0x80 and (it.style & 0xF) != 7
            if it.x >= x or (button and it.x + it.cx > x):
                it.x += dx
            elif it.x + it.cx > x:
                it.cx += dx
        d.cx += dx
        log.append(f"{ident}: {dx} dlu more at x={x}")
    for n, geo in NAME_FIT.get(ident, {}).items():
        for k, v in geo.items():
            setattr(d.items[n], k, v)


# string 57344 = app name: window title AND registry key HKCU\Software\psd\<name>. A new name keeps the English
# edition's settings apart from an installed Chinese copy ("bistro2").
APP_TITLE = "The Bistro 2"


MANIFEST = """<?xml version="1.0" encoding="UTF-8" standalone="yes"?>
<assembly xmlns="urn:schemas-microsoft-com:asm.v1" manifestVersion="1.0">
  <assemblyIdentity type="win32" name="TheBistro2.English" version="1.0.0.0" processorArchitecture="x86"/>
  <dependency>
    <dependentAssembly>
      <assemblyIdentity type="win32" name="Microsoft.Windows.Common-Controls" version="6.0.0.0"
                        processorArchitecture="x86" publicKeyToken="6595b64144ccf1df" language="*"/>
    </dependentAssembly>
  </dependency>
</assembly>
"""


def load_tsv(prefix):
    out = {}
    for p in sorted(glob.glob(os.path.join(ROOT, "translation", "b2", prefix + "*.tsv"))):
        with open(p, encoding="utf-8", newline="") as fh:
            for r in csv.DictReader(fh, delimiter="\t", quoting=csv.QUOTE_NONE):
                if r["id"] in out:
                    sys.exit(f"duplicate id {r['id']} in {p}")
                out[r["id"]] = r
    return out


class Text:
    def __init__(self, table, pseudo, prefix, dump=None):
        self.t, self.pseudo, self.prefix, self.dump = table, pseudo, prefix, dump
        self.n = self.used = 0
        self.errors, self.missing = [], []

    def __call__(self, uid, src_hash, src_len, fallback, source=None):
        self.n += 1
        if self.dump is not None:
            self.dump.append((uid, src_hash, source if source is not None else fallback))
            return fallback
        if self.pseudo:
            return f"{self.prefix}{self.n:x}"[:max(src_len, 2)]
        r = self.t.get(uid)
        if not r or not r.get("en"):
            self.missing.append(uid)
            return fallback
        if r["sha1"] != src_hash:
            self.errors.append(f"{uid}: source changed (sha1 {r['sha1']} != {src_hash})")
            return fallback
        en = r["en"].replace("\\n", "\n").replace("\\t", "\t")
        en, err = currency.encode_text(self.prefix, uid, en)  # the yen sign is the one allowed non-ASCII character
        if err or not currency.plain(en).isascii():
            self.errors.append(err or f"{uid}: non-ASCII English {en!r}")
            return fallback
        if self.prefix == "s" and re.search(r"%(?![nd%])", en.replace("%%", "")):
            # script text goes through FormatMessage/sprintf (Bistro 1: anything but %n / %% throws)
            self.errors.append(f"{uid}: stray '%' in script text: {en!r}")
            return fallback
        self.used += 1
        return en


# Original data bugs fixed in the English edition: (file pattern, exact line, replacement).
# Wild Grape Juice (R1J10-03, all 7 countries) has "[class]s" instead of "[class]", so the game never learns that it
# is a soft drink and guests never order it (fan reports; VERIFIED in the data 2026-12-11).
DATA_FIXES = [(r"menu/[a-z]+/j10/r1j10-03\.men", b"[class]s", b"[class]", 7)]  # (file pattern, old line, new line, files)


def build_scripts(base, out, text):
    fixed = [0] * len(DATA_FIXES)
    files = {}
    for rel, ln0, n, (s, e), src, _ in units.iter_units(base):
        files.setdefault(rel, []).append((ln0, n, s, e, src))
    for rel, spans in files.items():
        p = os.path.join(base, *rel.split("/"))
        lines = open(p, "rb").read().split(b"\r\n")
        changed = False
        # right-to-left within a line so earlier offsets stay valid
        for ln0, n, s, e, src in sorted(spans, key=lambda x: (x[0], -x[2])):
            en = text(units.uid(rel, ln0, n), units.h(src), len(src), None)
            if en is None:
                continue
            b = en.encode("ascii")
            line = lines[ln0]
            code = units.scripts.split_comment(line)[0]
            quoted = s > 0 and code[s - 1:s] == b'"'
            glued = re.match(rb"\*([a-z]+)(?=[\x81-\xfe])", src)
            if glued and not quoted:
                # developer typo "*name<text>" (no space; 3 item files): the original game read one unknown token
                # and the item had no name. Write a real key so the English is shown and the line stays a key.
                b = b"*" + glued.group(1) + b' "' + b + b'"'
            elif not quoted:
                # Every English span is quoted: the line reader lowercases everything outside quotes (patched, see
                # patch_lowercase), and the tokenizer splits on spaces outside quotes. A whole free line in quotes
                # is unwrapped by the patched reader.
                b = b'"' + b + b'"'
            lines[ln0] = line[:s] + b + line[e:]
            changed = True
        for k, (pat, old, new, _) in enumerate(DATA_FIXES):
            if re.fullmatch(pat, rel, re.I):
                i = lines.index(old)
                lines[i] = new
                changed = True
                fixed[k] += 1
        if changed:
            with open(os.path.join(out, *rel.split("/")), "wb") as fh:
                fh.write(b"\r\n".join(lines))
    for (pat, _, _, want), got in zip(DATA_FIXES, fixed):
        if got != want:
            raise SystemExit(f"DATA_FIXES: {pat} fixed {got} files, expected {want}")


# Rival restaurants that are in Latin letters in the original: shown in lower case there, with some misspellings.
SHOP_FIXES = {"monthly trand": "Monthly Trend", "ocean's tresure": "Ocean's Treasure", "sandy's kichen": "Sandy's Kitchen",
              "shan gri-la": "Shangri-La", "shang-hai": "Shanghai", "bombei": "Bombay", "new frontia": "New Frontier",
              "nowegian wood": "Norwegian Wood", "la italoano": "L'Italiano", "il blanca": "La Bianca",
              "don giobannni": "Don Giovanni", "donna vioretta": "Donna Violetta", "ben benuto": "Benvenuto",
              "beneditto": "Benedetto", "trattoria giuseppe mattiino": "Trattoria Giuseppe Mattino",
              "etoile d'agent": "Etoile d'Argent", "st.michel": "St. Michel", "dice house": "DICE HOUSE",
              "mather colorado": "Mother Colorado", "il sole di italia": "Il Sole d'Italia", "vita nova": "Vita Nuova",
              "la grand marie": "La Grande Marie", "trois chandelle": "Trois Chandelles", "le eclair": "L'Eclair",
              "le anis": "L'Anis", "le houblonniere": "La Houblonniere", "la ivresse": "L'Ivresse", "le odeon": "L'Odeon",
              "vent de orleans": "Vent d'Orleans", "burhunpur": "Burhanpur", "pokara": "Pokhara",
              "contagora": "Kontagora", "kimberly": "Kimberley", "hoambo": "Huambo"}
SMALL_WORDS = {"la", "le", "il", "de", "di", "del", "des", "et", "a", "the", "of", "en", "don"}


def shop_name(t):
    if t.lower() in SHOP_FIXES:
        return SHOP_FIXES[t.lower()]
    words = t.split()
    return " ".join(w if i and w.lower() in SMALL_WORDS else w[:1].upper() + w[1:] for i, w in enumerate(words))


def magazine_names(out):
    """spot/*.mag: quote the plain ASCII names in [name] and [shop] so the game keeps their capitals."""
    n = 0
    for f in sorted(os.listdir(os.path.join(out, "spot"))):
        if not f.lower().endswith(".mag"):
            continue
        p, sect = os.path.join(out, "spot", f), b""
        lines = open(p, "rb").read().split(b"\r\n")
        for i, ln in enumerate(lines):
            t = ln.strip()
            if t.startswith(b"["):
                sect = t.lower()
            elif sect in (b"[name]", b"[shop]") and re.fullmatch(rb"[A-Za-z][ -~]*", t):
                lines[i] = b'"' + shop_name(t.decode("ascii")).encode("ascii") + b'"'
                n += 1
        with open(p, "wb") as fh:
            fh.write(b"\r\n".join(lines))
    return n


def data_strings(p):
    """Big5 strings in .data/.rdata reached by exactly one absolute dword in the image (the EXE has no relocations,
    so refs are found by value; each was checked to be a single push/mov operand)."""
    pe, img = p.pe, p.pe.get_memory_mapped_image()
    base = pe.OPTIONAL_HEADER.ImageBase
    big5 = re.compile(rb"[\xa1-\xf9][\x40-\x7e\xa1-\xfe]")
    rows = []
    for s in pe.sections:
        if s.Name.rstrip(b"\0") not in (b".data", b".rdata"):
            continue
        d = s.get_data()
        for m in re.finditer(rb"[^\x00]{2,}\x00", d):
            b = m.group()[:-1]
            if not big5.search(b):
                continue
            try:
                t = b.decode("big5")
            except UnicodeDecodeError:
                continue
            if sum(1 for c in t if ord(c) > 0x3000) < 2:
                continue
            va = base + s.VirtualAddress + m.start()
            refs = [base + r.start() for r in re.finditer(re.escape(struct.pack("<I", va)), img)]
            if len(refs) != 1:
                continue
            end = m.end()
            while end < len(d) and d[end] == 0:
                end += 1
            rows.append({"va": va, "bytes": len(b), "room": min(end - m.start() - 1, len(b) + 3 & ~3),
                         "refs": refs, "text": t, "raw": b})
    return rows


def patch_no_cd(p, log):
    """CD check (0x40B6E5): reads Option\\CD-ROM, FindFirstFile on the disc, else 'insert the disc' (string 571/572).
    All data is installed, so skip to the success exit: at 0x40B763 (mov eax,[ebp-0x10]; cmp [eax-8],ebx)
    jmp 0x40B7BC, which destroys the three CStrings still alive and returns 1. VERIFIED by disassembly 2026-12-08."""
    o = p.off(0x40B763 - pepatch.BASE)
    assert bytes(p.b[o:o + 6]) == bytes.fromhex("8b45f03958f8"), "no-cd: unexpected bytes"
    p.b[o:o + 2] = bytes.fromhex("eb57")
    log.append("disc check skipped (all data installed)")


def patch_chart(p, log):
    """Restaurant Data charts (class at 0x406444): the guest-type legend starts 65 px from the right edge, room for 4-5
    Chinese characters; the hours are 10 px apart. Legend 115 px, hours 12 px, and 16 px boxes for the axis labels
    (10 px cut 'Mo', 'We'). The chart box itself is wider in D139/D185 (STRETCH)."""
    for at, old, new in ((0x406548, "83c0bf", "83c08d"),        # add eax, -65 -> -115
                         (0x41A387, "6a04", "6a06"), (0x41CDC6, "6a04", "6a06"),     # gap between hours (today, yesterday)
                         (0x406742, "8d4408fb", "8d4408f8"), (0x40674F, "83c00a", "83c010")):  # label box -5..+5 -> -8..+8
        o, old = p.off(at - pepatch.BASE), bytes.fromhex(old)
        assert bytes(p.b[o:o + len(old)]) == old, f"chart: unexpected bytes at {at:#x}"
        p.b[o:o + len(old)] = bytes.fromhex(new)
    log.append("charts: wider legend, hours and weekdays spaced out")


OUTLINE_FONT = "Arial"
FIXED_STRINGS = {400: "Arial"}  # game-view font face for CreatePointFont (was PMingLiU; DEFAULT_CHARSET)


def asm(va, parts):
    """Tiny assembler: parts are bytes, ('label', name) or (opcode_byte, name) for a short jump/jcc to a label,
    or ('call', target_va)."""
    def size(x):
        return 0 if x[0] == "label" else 5 if x[0] == "call" else 2
    pos, labels = 0, {}
    for x in parts:
        if isinstance(x, bytes):
            pos += len(x)
        else:
            if x[0] == "label":
                labels[x[1]] = pos
            pos += size(x)
    out = bytearray()
    for x in parts:
        if isinstance(x, bytes):
            out += x
        elif x[0] == "label":
            continue
        elif x[0] == "call":
            out += b"\xe8" + struct.pack("<i", x[1] - (va + len(out) + 5))
        else:
            rel = labels[x[1]] - (len(out) + 2)
            assert -128 <= rel <= 127, x
            out += bytes([x[0]]) + struct.pack("<b", rel)
    return bytes(out)


def patch_lowercase(p, log):
    """The script line reader (0x412410, 96 callers: every data file) trims each line and calls CString::MakeLower
    (0x47D4F4 -> _mbslwr) at 0x412471, so keywords match case-insensitively. That turned English into lower case.
    Replacement (same thiscall): CopyBeforeWrite (0x47D048), then
      - a line that starts AND ends with '"' (a whole free text line, quoted by our build): drop both quotes,
        keep case;
      - otherwise lower-case ASCII A-Z outside double quotes only (DBCS trail bytes skipped as _mbslwr did).
    VERIFIED by disassembly 2026-12-08 (reader 0x412410; tokenizer 0x4121B8 toggles on '"' and drops it)."""
    at = 0x412471
    o = p.off(at - pepatch.BASE)
    old = struct.unpack_from("<i", p.b, o + 1)[0] + at + 5
    assert p.b[o] == 0xE8 and old == 0x47D4F4, "lowercase: unexpected call"
    h = bytes.fromhex
    JE, JNE, JB, JBE, JA, JMP = 0x74, 0x75, 0x72, 0x76, 0x77, 0xEB

    def cave(va):
        return asm(va, [
            h("56"), h("8bf1"), ("call", 0x47D048), h("8b36"),        # push esi; esi=this; CopyBeforeWrite; esi=data
            h("803e22"), (JNE, "low"),                                # first char '"'?
            h("8bc6"), ("label", "f"), h("803800"), (JE, "fe"), h("40"), (JMP, "f"),
            ("label", "fe"), h("48"), h("3bc6"), (JBE, "low"),        # eax = last char, len >= 2
            h("803822"), (JNE, "low"),
            h("c60000"),                                              # drop closing quote
            h("8bd6"), ("label", "m"), h("8a4201"), h("8802"), h("42"), h("84c0"), (JNE, "m"),  # shift left 1
            h("836ef802"), h("5e"), h("c3"),                          # nDataLength -= 2
            ("label", "low"), h("33d2"),
            ("label", "l"), h("8a06"), h("84c0"), (JE, "done"),
            h("3c22"), (JNE, "n1"), h("80f201"), (JMP, "next"),
            ("label", "n1"), h("3c81"), (JB, "n2"), h("807e0100"), (JE, "next"), h("46"), (JMP, "next"),
            ("label", "n2"), h("84d2"), (JNE, "next"),
            h("3c41"), (JB, "next"), h("3c5a"), (JA, "next"), h("0c20"), h("8806"),
            ("label", "next"), h("46"), (JMP, "l"),
            ("label", "done"), h("5e"), h("c3"),
        ])
    va = p.alloc_code(cave)
    struct.pack_into("<i", p.b, o + 1, va - (at + 5))
    log.append("script reader: keeps quoted text's case")


def patch_morning_check(p, log):
    """Original-game crash. Before opening, 0x422E08 calls 0x42B192 (thiscall, returns al: 1 = may open), which
    compares the age of the kitchen, register and restroom ([this+0x1C0/0x1C4/0x1C8]) without a null check. The
    pointers are 0 when the item is not placed (they are cleared at 0x4220A5 / 0x428C14 and when replacing one);
    every other use checks for 0. A playtest crashed here 2026-12-11 (APPCRASH at 0x47CF6C, null+0xB4, called from
    0x405C92 <- 0x42DC40 <- 0x42B1C0). Fix: return 0 when any of the three is missing, so the day stays closed
    with message 855 (reworded: 'missing or too old'). VERIFIED by disassembly and crash dump 2026-12-11."""
    at = 0x42B192
    o = p.off(at - pepatch.BASE)
    assert bytes(p.b[o:o + 5]) == bytes.fromhex("b849974900"), "morning check: unexpected bytes"
    h = bytes.fromhex
    JE, JMP = 0x74, 0xEB

    def cave(va):
        code = asm(va, [
            (JMP, "chk"),
            ("label", "bad"), h("32c0"), h("c3"),                    # xor al,al; ret
            ("label", "chk"),
            h("8b81c0010000"), h("85c0"), (JE, "bad"),               # mov eax,[ecx+0x1C0]; test; je
            h("8b81c4010000"), h("85c0"), (JE, "bad"),
            h("8b81c8010000"), h("85c0"), (JE, "bad"),
            h("b849974900"),                                          # the replaced mov eax, 0x499749
        ])
        return code + b"\xe9" + struct.pack("<i", (at + 5) - (va + len(code) + 5))
    va = p.alloc_code(cave)
    p.b[o:o + 5] = b"\xe9" + struct.pack("<i", va - (at + 5))
    log.append("morning check: no crash when the kitchen, register or restroom is missing")


def patch_low_stock_list(p, log):
    """Status panel message 841 'Ingredients for %1 are running low.': the game joins the dish names as ' ' + name
    (0x436AE5 pushes " " at 0x4BC748, then appends the name), so one dish reads 'for  Squid Ink Risotto' and several
    run together with no separator. Use ", " as separator and pass the text from its third character (0x43720C:
    push [ebp-0x40] -> cave: mov eax,[ebp-0x40]; add eax,2; push eax; lea eax,[ebp+0xC]). The message is only
    built when the list is not empty (0x4371FF), so it always starts with ", ". VERIFIED by disassembly 2026-12-11."""
    at = 0x436AE5
    o = p.off(at - pepatch.BASE)
    assert bytes(p.b[o:o + 5]) == b"\x68" + struct.pack("<I", 0x4BC748), "low stock: unexpected separator push"
    struct.pack_into("<I", p.b, o + 1, pepatch.BASE + p.alloc(b", \0"))
    at = 0x43720C
    o = p.off(at - pepatch.BASE)
    assert bytes(p.b[o:o + 6]) == bytes.fromhex("ff75c08d450c"), "low stock: unexpected push"

    def cave(va):
        code = bytes.fromhex("8b45c0" "83c002" "50" "8d450c")
        return code + b"\xe9" + struct.pack("<i", (at + 6) - (va + len(code) + 5))
    va = p.alloc_code(cave)
    p.b[o:o + 6] = b"\xe9" + struct.pack("<i", va - (at + 5)) + b"\x90"
    log.append("low stock message: dish names joined with ', '")
    # Message 523 'Ordered: %1.': the same function joins the ordered dishes as name + ",", leaving 'A,B,'. Use ", "
    # and cut the last two characters in place before the push at 0x437184 (push [ebp-0x34]; the CString was built
    # by += so its buffer is not shared): 'Ordered: A, B.'
    # Both places that append to the list (0x436D05 with "," at 0x4BC75C, 0x437127 with "," at 0x4BC76C) add
    # name + separator, so the list always ends with the separator.
    sep = pepatch.BASE + p.alloc(b", \0")
    for at, old in ((0x436D05, 0x4BC75C), (0x437127, 0x4BC76C)):
        o = p.off(at - pepatch.BASE)
        assert bytes(p.b[o:o + 5]) == b"\x68" + struct.pack("<I", old), f"order list: unexpected push at {at:X}"
        struct.pack_into("<I", p.b, o + 1, sep)
    at = 0x437184
    o = p.off(at - pepatch.BASE)
    assert bytes(p.b[o:o + 6]) == bytes.fromhex("ff75cc8d4598"), "order list: unexpected push"

    def cave2(va):
        code = bytes.fromhex(
            "8b45cc"            # mov eax,[ebp-0x34]
            "8b48f8"            # mov ecx,[eax-8]      (length)
            "83f902" "7c0a"     # cmp ecx,2; jl +10
            "83e902"            # sub ecx,2
            "8948f8"            # mov [eax-8],ecx
            "c6040800"          # mov byte [eax+ecx],0
            "50"                # push eax
            "8d4598")           # lea eax,[ebp-0x68]   (replaced)
        return code + b"\xe9" + struct.pack("<i", (at + 6) - (va + len(code) + 5))
    va = p.alloc_code(cave2)
    p.b[o:o + 6] = b"\xe9" + struct.pack("<i", va - (at + 5)) + b"\x90"
    log.append("order message: dish names joined with ', ', no trailing comma")


def patch_floating_frame(p, log):
    """Status panel (a floating control bar in MFC's CMiniDockFrameWnd): Create (0x487D3D) uses WS_SYSMENU, so Windows
    10/11 draw a red close button; closing it loses the panel for the session (the game has no View menu). Same fix as
    Bistro 1: clear WS_SYSMENU in both style constants (0x487D4F / 0x487D63: mov eax, 0x80C83B00 / 0x80C83300); then
    Create's system-menu edit would use GetSystemMenu's NULL result: at 0x487DB2 (call [GetSystemMenu], its two args
    pushed at 0x487D93/0x487D9B) drop the args and jump to the CString set-up at 0x487DD0, and make the 'Hide' item
    block's je at 0x487DEB a jmp. ebx (the menu) is not used afterwards (only popped). The frame's own later
    GetSystemMenu at 0x440F14 checks for NULL. VERIFIED by disassembly 2026-12-11."""
    for at, old in ((0x487D4F, 0x80C83B00), (0x487D63, 0x80C83300)):
        o = p.off(at - pepatch.BASE)
        assert p.b[o] == 0xB8 and struct.unpack_from("<I", p.b, o + 1)[0] == old, f"floating frame: bytes at {at:X}"
        struct.pack_into("<I", p.b, o + 1, old & ~0x00080000)
    for at, old, new in ((0x487DB2, "ff15b4ce4f00", "83c408eb1990"),   # add esp,8 / jmp 0x487DD0 / nop
                         (0x487DEB, "7423", "eb23")):                   # skip the 'Hide' menu item
        o = p.off(at - pepatch.BASE)
        assert bytes(p.b[o:o + len(old) // 2]) == bytes.fromhex(old), f"floating frame: bytes at {at:X}"
        p.b[o:o + len(new) // 2] = bytes.fromhex(new)
    log.append("floating frame: no close button")


def patch_panel_title(p, log):
    """The status panel's caption is empty. CMiniDockFrameWnd takes its title from the dock bar's window text, which
    the game never sets. Right after floating the bar (call 0x48D4AF at 0x440EE9), detour 'push [esi+0xD8]' (bar hwnd)
    at 0x440EEE through a cave: dock = GetParent(bar); SetWindowTextA(dock, "Status"); SetWindowTextA(GetParent(dock),
    "Status"); then the replaced push and back to 0x440EF4. eax/ecx/edx are dead there (0x440EF4 loads edi, the call
    sets eax). VERIFIED by disassembly 2026-12-11."""
    at, back = 0x440EEE, 0x440EF4
    o = p.off(at - pepatch.BASE)
    assert bytes(p.b[o:o + 6]) == bytes.fromhex("ffb6d8000000"), "panel title: unexpected bytes"
    imp = {i.name: i.address for e in p.pe.DIRECTORY_ENTRY_IMPORT for i in e.imports if i.name}
    gp, sw = struct.pack("<I", imp[b"GetParent"]), struct.pack("<I", imp[b"SetWindowTextA"])
    title = struct.pack("<I", pepatch.BASE + p.alloc(b"Status" + bytes(1)))
    h = bytes.fromhex

    def cave(va):
        c = h("ffb6d8000000") + h("ff15") + gp            # GetParent(bar) -> dock
        c += h("50") + h("68") + title + h("50") + h("ff15") + sw + h("58")   # SetWindowTextA(dock, title)
        c += h("50") + h("ff15") + gp                     # GetParent(dock) -> mini frame
        c += h("68") + title + h("50") + h("ff15") + sw   # SetWindowTextA(frame, title)
        c += h("ffb6d8000000")                            # the replaced instruction
        return c + h("e9") + struct.pack("<i", back - (va + len(c) + 5))
    va = p.alloc_code(cave)
    p.b[o:o + 6] = h("e9") + struct.pack("<i", va - (at + 5)) + h("90")
    log.append("status panel title: Status")


def patch_title_separator(p, log):
    """Main window title: CMainFrame (0x440FD8) builds app title + " " (0x4BC90C) + document name, which reads 'The
    Bistro 2 Italian Kitchen.BIW'. Point the push at 0x440FFE to " - " (MFC's own style: 'The Bistro 2 - ...').
    VERIFIED by disassembly 2026-12-11."""
    at = 0x440FFE
    o = p.off(at - pepatch.BASE)
    assert bytes(p.b[o:o + 5]) == b"\x68" + struct.pack("<I", 0x4BC90C), "title separator: unexpected bytes"
    struct.pack_into("<I", p.b, o + 1, pepatch.BASE + p.alloc(b" - \0"))
    log.append("window title: 'The Bistro 2 - <restaurant>'")


def patch_empty_reservations(p, log):
    """Reservation lists (Opening D170, Today's/Yesterday's Data D139/D185): for rows without a reservation the game
    greys out the controls (CWnd::EnableWindow(FALSE), 0x47C77A), so five grey 'guests' labels remain under an empty
    list. For the unit labels only (ID tables 0x4BCC58, 0x4BBA48, 0x4BBA90 = 1303,1305,1306,1308,1310) call
    CWnd::ShowWindow(SW_HIDE) (0x47C738, same thiscall(int), ret 4) instead; the time and count boxes are empty anyway.
    The dialogs are created anew each time, so rows with a reservation still show '13:00  2  guests'.
    VERIFIED by disassembly 2026-12-11 (loops at 0x4461A4, 0x41A678, 0x41D0B7)."""
    for at in (0x4461BD, 0x41A698, 0x41D0D7):
        o = p.off(at - pepatch.BASE)
        assert p.b[o] == 0xE8 and struct.unpack_from("<i", p.b, o + 1)[0] + at + 5 == 0x47C77A, \
            f"empty reservations: unexpected call at {at:X}"
        struct.pack_into("<i", p.b, o + 1, 0x47C738 - (at + 5))
    log.append("reservations: empty rows hide their 'guests' label")


def pad_profile(d, ident, log):
    """Hire Waiter / Hire Cook (D151/D152): the applicant's profile is a bordered static (#13, WS_BORDER|SS_SUNKEN),
    so the text touches the border. Keep the border as an empty frame item (SS_WHITEFRAME draws no interior) and move
    the text 3 dlu inside it."""
    import copy
    it = d.items[13]
    assert it.id == 1095 and it.style == 0x50821000, f"{ident}: profile box changed"
    frame = copy.copy(it)
    frame.style, frame.title = 0x50821009, ""
    frame.id = d.items[12].id                     # the hidden static next to it: id -1 in this template's format
    it.style &= ~0x00801000
    it.x, it.y, it.cx, it.cy = it.x + 3, it.y + 2, it.cx - 5, it.cy - 4
    d.items.append(frame)
    log.append(f"{ident}: profile text inset from its border")


def layout_panel(d, log):
    """Status panel D155 (372x72 dlu, as Bistro 1's redesign): one grid; picture, place, date + clock, then labels
    left-aligned and values right-aligned to the panel's right margin; the two message lines become plain text under
    a separator instead of sunken boxes. Runs after currency.dialog (which hides the unit labels)."""
    import copy
    it = d.items
    geo = {2: (4, 4, 44, 33), 3: (54, 6, 80, 8), 4: (54, 17, 80, 18), 0: (138, 4, 92, 9), 11: (138, 14, 70, 20),
           5: (236, 4, 56, 8), 6: (236, 15, 56, 8), 7: (236, 26, 56, 8),
           8: (292, 4, 76, 8), 9: (292, 15, 76, 8), 10: (292, 26, 76, 8),
           1: (4, 43, 364, 17), 15: (4, 61, 364, 9)}
    for n, (x, y, cx, cy) in geo.items():
        it[n].x, it[n].y, it[n].cx, it[n].cy = x, y, cx, cy
    for n in (5, 6, 7):
        it[n].style = 0x50020000                          # SS_LEFT
    it[1].style = 0x50020000                              # plain text, 2 lines
    it[15].style = 0x5002400C                             # one line, '...' when too long
    sep = copy.copy(it[5])
    sep.style, sep.x, sep.y, sep.cx, sep.cy, sep.title = 0x50000010, 4, 40, 364, 1, ""   # SS_ETCHEDHORZ
    sep.id = 0xFFFF if sep.id < 0x10000 else 0xFFFFFFFF
    d.items.append(sep)
    log.append("D155: status panel re-laid out, separator above the messages")


def patch_caption_painter(p, log):
    """CMainFrame::OnCreate hooks the frame with a 1997 'gradient caption' painter (CSubclassWnd-style hook at
    0x44628D -> 0x4526AA; same design as Bistro 1). On Windows Vista-11 it forces the classic frame and draws the
    caption buttons over the menu bar. Skip the install (push 0x400 / push esi / lea ecx,[esi+0x168] / call,
    callee 'ret 8') so Windows draws the frame. VERIFIED by disassembly 2026-12-08."""
    at = 0x440DE6
    o = p.off(at - pepatch.BASE)
    want = bytes.fromhex("6800040000" "56" "8d8e68010000" "e896540000")
    assert bytes(p.b[o:o + len(want)]) == want, "caption painter: unexpected bytes"
    p.b[o:o + len(want)] = bytes.fromhex("90") * len(want)
    log.append("caption painter install skipped")


def patch_outline_font(p, log):
    """Outlined text (0x43FD38, 0x43FF55) calls CreateFontA(h,0,0,0, 600, 0,0,0, SHIFTJIS_CHARSET, 0,0,0, 0x30,
    face) with face = an empty BSS buffer (0x4C69DC / 0x4C69E0, referenced only by these pushes). On a Western PC
    that picks a Japanese font or a fallback. Ask for Arial / ANSI_CHARSET (same fix as Bistro 1).
    VERIFIED by disassembly 2026-12-08."""
    va = pepatch.BASE + p.alloc(OUTLINE_FONT.encode("ascii") + bytes(1))
    for face_push, old in ((0x43FD1B, 0x4C69DC), (0x43FF38, 0x4C69E0)):
        o = p.off(face_push - pepatch.BASE)
        assert bytes(p.b[o:o + 5]) == bytes.fromhex("68") + struct.pack("<I", old), "outline font: face push"
        assert bytes(p.b[o + 5:o + 7]) == bytes.fromhex("6a30"), "outline font: pitch push"
        struct.pack_into("<I", p.b, o + 1, va)
        c = o + 7 + 3  # push 0x30 / push ebx x3 / push 0x80
        assert bytes(p.b[c:c + 5]) == bytes.fromhex("6880000000"), "outline font: charset push"
        p.b[c + 1] = 0  # ANSI_CHARSET
    log.append(f"outline font -> {OUTLINE_FONT}, ANSI_CHARSET")


def build_exe(base, out, text, log):
    path = os.path.join(base, EXE)
    raw = open(path, "rb").read()
    if hashlib.sha256(raw).hexdigest() != EXE_SHA256:
        sys.exit(f"{EXE} is not the Wayi v2.1.0.0 update")
    p = pepatch.PE(raw)

    # program icon (before any section growth): English lettering (tools/b2/images.py; same size, written in place)
    icons = images.icon_patches(bytes(p.b))
    for t in p.pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if t.id != 3:
            continue
        for e in t.directory.entries:
            for lang in e.directory.entries:
                new = icons.pop((3, e.id, lang.id), None)
                if new is not None:
                    ds = lang.data.struct
                    assert len(new) == ds.Size
                    o = p.off(ds.OffsetToData)
                    p.b[o:o + ds.Size] = new
                    log.append(f"icon {e.id}/{lang.id}: English")
    assert not icons, f"icons not found: {list(icons)}"
    bitmaps = images.bitmap_patches(bytes(p.b))  # EXE pictures with lettering (same size, in place)
    for t in p.pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if t.id != 2:
            continue
        for e in t.directory.entries:
            for lang in e.directory.entries:
                new = bitmaps.pop((2, e.id, lang.id), None)
                if new is not None:
                    ds = lang.data.struct
                    assert len(new) == ds.Size
                    o = p.off(ds.OffsetToData)
                    p.b[o:o + ds.Size] = new
                    log.append(f"bitmap {e.id}/{lang.id}: English")
    assert not bitmaps, f"bitmaps not found: {list(bitmaps)}"

    def tr(uid, s):
        if not isinstance(s, str) or not s or s.isascii():
            return s
        h = hashlib.sha1(s.encode("utf-16le")).hexdigest()[:12]
        return text(uid, h, len(s.encode("big5", "replace")), s)

    for t in p.pe.DIRECTORY_ENTRY_RESOURCE.entries:
        if t.id not in (4, 5, 6, 240):
            continue
        for e in t.directory.entries:
            for lang in e.directory.entries:
                ds = lang.data.struct
                orig = p.pe.get_data(ds.OffsetToData, ds.Size)
                if t.id == 240 and e.id == 173 and text.dump is None:
                    continue  # loan amounts: rewritten by currency.patch_dlginit
                if t.id == 240:  # RT_DLGINIT: combo/list box start-up items
                    recs, q = [], 0
                    while q + 8 <= len(orig) and struct.unpack_from("<H", orig, q)[0]:
                        ctl, msg, n = struct.unpack_from("<HHI", orig, q)
                        recs.append([ctl, msg, orig[q + 8:q + 8 + n]])
                        q += 8 + n
                    for i, r in enumerate(recs):
                        b = r[2].split(bytes(1))[0]
                        try:
                            src = b.decode("big5")
                        except UnicodeDecodeError:
                            src = b.decode("shift_jis", "replace")  # Japanese leftovers (D130 'none', D173 loans)
                        en = tr(f"dlginit:{e.id}:{i}", src)
                        if en != src:
                            r[2] = en.encode("ascii") + bytes(1)
                    new = b"".join(struct.pack("<HHI", c, m, len(b)) + b for c, m, b in recs) + bytes(2)
                    if new[:-2] == orig[:len(new) - 2] and len(orig) >= len(new):
                        new = orig
                elif t.id == 4:
                    m = resfmt.parse_menu(orig)
                    for path_, it in resfmt.walk_menu(m["items"]):
                        it.text = tr(f"menu:{e.id}:{'.'.join(map(str, path_))}", it.text)
                    new = resfmt.build_menu(m)
                elif t.id == 5:
                    d = resfmt.parse_dialog(orig)
                    d.title = tr(f"dlg:{e.id}:title", d.title)
                    for i, it in enumerate(d.items):
                        it.title = tr(f"dlg:{e.id}:{i}:{it.id}", it.title)
                    if d.font and (not d.font[4].isascii() or "MingLiU" in d.font[4]):
                        ps, wt, ital, cs, _face = d.font
                        d.font = (DIALOG_PT if ps == 9 else ps, wt, ital, 0 if cs is not None else None, DIALOG_FACE)
                    if text.dump is None:
                        log.extend(dlgfit.widen(d, f"D{e.id}"))
                        stretch(d, f"D{e.id}", log)
                        currency.dialog(d, f"D{e.id}", log)
                        if e.id == 155:
                            layout_panel(d, log)
                        if e.id in (151, 152):
                            pad_profile(d, f"D{e.id}", log)
                        for it in d.items:                              # Advertising prices: '$50,000'
                            if isinstance(it.title, str) and re.fullmatch(r"[$][0-9,]+", it.title):
                                it.title = chr(0xA5) + it.title[1:]
                    new = resfmt.build_dialog(d)
                else:
                    lst = resfmt.parse_strings(orig)
                    for i in range(16):
                        sid = (e.id - 1) * 16 + i
                        if sid == 57344 and text.dump is None:
                            lst[i] = APP_TITLE
                        elif sid in FIXED_STRINGS and text.dump is None:
                            lst[i] = FIXED_STRINGS[sid]
                        elif lst[i]:
                            lst[i] = tr(f"str:{sid}", lst[i])
                    new = resfmt.build_strings(lst)
                if new != orig:
                    if len(new) <= ds.Size:
                        o = p.off(ds.OffsetToData)
                        p.b[o:o + ds.Size] = new + b"\0" * (ds.Size - len(new))
                    else:
                        rva = p.alloc(new)
                        struct.pack_into("<I", p.b, ds.get_file_offset(), rva)
                    struct.pack_into("<I", p.b, ds.get_file_offset() + 4, len(new))
                    log.append(f"res {t.id}/{e.id}: {ds.Size} -> {len(new)}")

    for r in data_strings(p):
        src = r["text"]
        en = text(f"data:{r['va']:06X}", hashlib.sha1(r["raw"]).hexdigest()[:12], r["bytes"], None, src)
        if en is None:
            continue
        b = en.encode("ascii")
        o = p.off(r["va"] - pepatch.BASE)
        if len(b) < r["room"]:
            p.b[o:o + r["room"]] = b + b"\0" * (r["room"] - len(b))
        else:
            va = pepatch.BASE + p.alloc(b + b"\0")
            ro = p.off(r["refs"][0] - pepatch.BASE)
            assert struct.unpack_from("<I", p.b, ro)[0] == r["va"]
            struct.pack_into("<I", p.b, ro, va)
            log.append(f"data {r['va']:06X}: moved")

    patch_no_cd(p, log)
    patch_outline_font(p, log)
    patch_chart(p, log)
    patch_lowercase(p, log)
    patch_caption_painter(p, log)
    patch_morning_check(p, log)
    patch_floating_frame(p, log)
    patch_panel_title(p, log)
    patch_title_separator(p, log)
    patch_empty_reservations(p, log)
    patch_low_stock_list(p, log)
    currency.patch_exe(p, log)
    display.patch_display(p, log)
    if out:
        with open(os.path.join(out, EXE), "wb") as fh:
            fh.write(p.finish())


def convert_movies(out):
    """What Setup does at install time (installer/MovieHook.cs): playable movies with English lettering."""
    import subprocess
    import tempfile
    csc = r"C:\Windows\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
    inst = os.path.join(ROOT, "installer")
    errors = []
    with tempfile.TemporaryDirectory() as td:
        exe = os.path.join(td, "ivconv.exe")
        src = [os.path.join(ROOT, "tools", "video", "mkvideo1.cs")]
        src += [os.path.join(inst, n) for n in ("Indeo3.cs", "Video1Enc.cs", "AviIO.cs", "MovieConvert.cs", "MovieEdits.cs")]
        subprocess.run([csc, "/nologo", "/optimize", "/out:" + exe] + src, check=True, stdout=subprocess.DEVNULL)
        for name in ("Open.avi", "ABOUT.AVI", "GREAT.AVI"):
            p = os.path.join(out, "MOVIE", name)
            r = subprocess.run([exe, p, p, "--edits", os.path.join(ROOT, "translation", "b2", "movies.dat")],
                               capture_output=True, text=True)
            if r.returncode:
                errors.append(f"movie {name}: {r.stderr.strip()}")
    return errors


def main():
    args = [a for a in sys.argv[1:] if not a.startswith("--")]
    if "--dump-exe" in sys.argv:
        rows = []
        t = Text({}, False, "e", dump=rows)
        build_exe(args[0], None, t, [])
        with open(args[1], "w", encoding="utf-8", newline="\n") as fh:
            fh.write("id\tsha1\tsource\n")
            for uid, h, s in rows:
                fh.write(f"{uid}\t{h}\t{s.replace(chr(9), '\\t').replace(chr(13), '').replace(chr(10), '\\n')}\n")
        print(f"{len(rows)} EXE units -> {args[1]}")
        return
    pseudo = "--pseudo" in sys.argv
    base, out = args
    if os.path.exists(out):
        sys.exit(f"refusing: {out} exists")
    shutil.copytree(base, out)
    rd = open(os.path.join(HERE, "Readme.txt"), "rb").read()
    assert rd.isascii(), "Readme.txt must be ASCII"
    if "--portable" in sys.argv:   # a ready folder without Setup: it must be told where it is (registry settings)
        shutil.copy(os.path.join(HERE, "register.cmd"), os.path.join(out, "Set up The Bistro 2.cmd"))
        a, b = rd.index(b"Start the game from"), rd.index(b"No CD is needed")
        rd = rd[:a] + (b'1. Double-click "Set up The Bistro 2.cmd" once. It tells the game where its\n'
                       b"   files are (settings for your Windows user only). Run it again if you move\n"
                       b"   this folder.\n2. Start bistro2.exe.\n\n") + rd[b:]
        import mdhtml
        with open(os.path.join(ROOT, "manual", "b2_manual.md"), encoding="utf-8") as fh:
            page = mdhtml.convert(fh.read()).replace("\n", "\r\n").encode("ascii")
        with open(os.path.join(out, "Manual.html"), "wb") as fh:
            fh.write(page)
    with open(os.path.join(out, "Readme.txt"), "wb") as fh:  # replaces the Chinese readme
        fh.write(rd.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n"))
    # modern (visual-styles) common controls, as in Bistro 1; bistro2.exe has no embedded manifest
    with open(os.path.join(out, EXE + ".manifest"), "w", encoding="utf-8", newline="\r\n") as fh:
        fh.write(MANIFEST)
    st = Text(load_tsv("scripts"), pseudo, "s")
    et = Text(load_tsv("exe"), pseudo, "e")
    log = []
    build_scripts(base, out, st)
    magazine_names(out)
    build_exe(base, out, et, log)
    img_errors = images.build(base, out, log=log)
    img_errors += samples.build(base, out, log=log)
    print(f"scripts: {st.n} units, {st.used} translated; exe: {et.n} units, {et.used} translated; "
          f"{len(log)} log lines")
    with open(out.rstrip("/\\") + "_log.txt", "w", encoding="utf-8") as fh:
        fh.write("\n".join(log + ["missing: " + m for m in st.missing + et.missing]) + "\n")
    if "--portable" in sys.argv:
        img_errors += convert_movies(out)
    for err in st.errors + et.errors + img_errors:
        print("ERROR", err)
    if st.errors or et.errors or img_errors:
        sys.exit(1)


if __name__ == "__main__":
    main()
