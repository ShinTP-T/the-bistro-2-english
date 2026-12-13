"""English for the three sample restaurants (sample/*.BIW, the Sample Restaurants menu).

The saves are MFC CArchive streams. Text is stored as CStrings (length byte, or 0xFF + u16, then Big5 bytes),
already processed by the game: '%n' became CRLF, '%%' became '%', and a lone '%' was dropped. The saves also
hold stale buffer slack with fragments of script files; those are not CStrings the game reads.

A CString is replaced only when its whole text is a known source text (from the script/EXE units, processed the
same way), so a byte run that only looks like a length prefix is never touched (VERIFIED: 0 overlaps, every
replaced string ends exactly where its length says). The restaurant names are the only texts that are not in
the scripts (SAMPLE_NAMES). File names become ASCII: the game opens them with ANSI calls.

usage: python -I tools/b2/samples.py <game folder> <out folder>
"""
import csv
import glob
import os
import re
import struct
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.join(ROOT, "tools", "exe"))
sys.path.insert(0, HERE)
import currency  # noqa: E402
import units  # noqa: E402

# source file name hash (sha1[:12] of the UTF-8 name) -> (new file name, restaurant name in English)
SAMPLE_NAMES = {
    "1fcb9fff78c9": ("China Delight.BIW", "China Delight"),
    "a08b5e1472cf": ("Italian Kitchen.BIW", "Italian Kitchen"),
    "23bff0a00c28": ("Kenyan Plains.BIW", "Kenyan Plains"),
}


def _rows(p):
    return list(csv.DictReader(open(p, encoding="utf-8"), delimiter="\t", quoting=csv.QUOTE_NONE))


def processed(s):
    """Text as the game keeps it after reading a script line: %n -> CRLF, %% -> %, other '%' dropped."""
    out, i = [], 0
    while i < len(s):
        if s[i] == "%" and i + 1 < len(s):
            nx = s[i + 1]
            if nx == "n":
                out.append("\r\n")
                i += 2
                continue
            if nx == "%":
                out.append("%")
                i += 2
                continue
            i += 1
            continue
        out.append(s[i])
        i += 1
    return "".join(out)


def text_map(base, translation_dir):
    """Processed Big5 source bytes -> processed English (str), for every script text."""
    en = {}
    for p in glob.glob(os.path.join(translation_dir, "*.tsv")):
        for r in _rows(p):
            en[r["id"]] = r["en"]
    m = {}
    for rel, ln0, n, _, _, src in units.iter_units(base):
        i = units.uid(rel, ln0, n)
        if i not in en:
            continue
        s = src.replace("\\n", "\n").replace("\\t", "\t")
        for enc in ("big5", "shift_jis"):
            try:
                key = processed(s).encode(enc)
            except UnicodeEncodeError:
                continue
            m.setdefault(key, processed(en[i]))
            # saves keep some texts (staff bios, dish descriptions) with a line break at the end
            m.setdefault(key + b"\r\n", processed(en[i]) + "\r\n")
    return m


def cstrings(b):
    """Yield (prefix_offset, text_offset, length) for every length-prefixed byte run of Big5/ASCII text."""
    pat = re.compile(rb"(?:[\x81-\xfe][\x40-\xfe]|[\x20-\x7e\r\n\t])+")
    for i in range(len(b) - 2):
        n, st = b[i], i + 1
        if n == 0xFF:
            n, st = struct.unpack_from("<H", b, i + 1)[0], i + 3
        if n < 2 or st + n > len(b):
            continue
        s = b[st:st + n]
        if re.search(rb"[\x81-\xfe]", s) and pat.fullmatch(s):
            yield i, st, n


def pack(raw):
    return (bytes([len(raw)]) if len(raw) < 0xFF else b"\xff" + struct.pack("<H", len(raw))) + raw


def translate(b, tmap, name_en):
    hits = []
    for i, st, n in cstrings(b):
        s = b[st:st + n]
        if s in tmap:
            hits.append((i, st, n, tmap[s]))
    # the restaurant name: the CString at offset 0x0C
    n0 = b[0x0C]
    assert 0 < n0 < 0xFF and re.search(rb"[\x81-\xfe]", b[0x0D:0x0D + n0]), "sample: name not at 0x0C"
    hits.append((0x0C, 0x0D, n0, name_en))
    hits.sort()
    for a, c in zip(hits, hits[1:]):
        if c[0] < a[1] + a[2]:
            raise ValueError(f"sample: overlapping strings at {a[0]:#x} / {c[0]:#x}")
    out = bytearray(b)
    for i, st, n, en in reversed(hits):
        t, err = currency.encode_text("s", "sample", en)
        if err:
            raise ValueError(err)
        raw = t.encode("ascii")
        out[i:st + n] = pack(raw)
    return bytes(out), len(hits)


def build(base, out, log=None):
    """Write English copies of sample/*.BIW (ASCII names) into out/sample. Returns a list of errors."""
    import hashlib
    errors = []
    sdir = os.path.join(base, "sample")
    if not os.path.isdir(sdir):
        return ["sample folder missing"]
    tmap = text_map(base, os.path.join(ROOT, "translation", "b2"))
    os.makedirs(os.path.join(out, "sample"), exist_ok=True)
    for fn in sorted(os.listdir(sdir)):
        b = open(os.path.join(sdir, fn), "rb").read()
        h = hashlib.sha1(b).hexdigest()[:12]
        if h not in SAMPLE_NAMES:
            errors.append(f"sample: unknown file (hash {h})")
            continue
        new_name, name_en = SAMPLE_NAMES[h]
        try:
            nb, n = translate(b, tmap, name_en)
        except ValueError as e:
            errors.append(str(e))
            continue
        with open(os.path.join(out, "sample", new_name), "wb") as fh:
            fh.write(nb)
        old = os.path.join(out, "sample", fn)
        if fn != new_name and os.path.exists(old) and os.path.abspath(old).startswith(os.path.abspath(out)):
            os.remove(old)  # the copied Chinese-named original inside the build output
        if log is not None:
            log.append(f"sample {new_name}: {n} strings")
    return errors


if __name__ == "__main__":
    errs = build(sys.argv[1], sys.argv[2], log := [])
    print("\n".join(log + ["ERROR " + e for e in errs]))
