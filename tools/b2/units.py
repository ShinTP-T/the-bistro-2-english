"""Bistro 2 script units: tools/text/scripts.py plus the Bistro 2 file quirks.

  * BCountry.lst (loaded by the EXE): only the last column (country display name) is text, on every line,
    including the '*japan' default line.
  * SOUNDS/BGM/MUSIC.BCL: 'LABEL file.wav' with ONE space: only LABEL is text.
  * Japanese leftovers (PERSON/japan/WAITER/PSD00-02.PSN, *fj values): Shift-JIS, not Big5. decode() picks the
    encoding for display; ids/hashes are always over the raw bytes, and the English replaces the bytes.

usage: python -I units.py dump <gamedir> <out.tsv>
"""
import hashlib
import os
import re
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "text"))
import scripts  # noqa: E402

SKIP_EXTS = set()  # every text extension is loaded by Bistro 2 (BCountry.lst included)


def units_in_line(rel, code):
    up = rel.upper()
    if up.endswith(".LST"):
        if code.lstrip().startswith(b";"):
            return
        m = re.search(rb"\s(\S+)\s*$", code)
        if m and scripts.has_dbcs(m.group(1)):
            yield m.start(1), m.end(1)
        return
    if up.endswith(".BCL"):
        m = re.match(rb"(\s*)(.*?\S)\s+([\x21-\x7e]+\.wav)\s*$", code, re.I)
        if m and scripts.has_dbcs(m.group(2)):
            yield m.start(2), m.end(2)
            return
    yield from scripts.units_in_line(code, None)


def is_sjis(rel, code, span):
    """Shift-JIS text inside the Big5 data (VERIFIED by decoding: PSD00-02 under japan, '*fj' values)."""
    if re.search(r"PERSON/japan/WAITER/PSD0[0-2]\.PSN$", rel, re.I):
        return True
    return re.match(rb"\s*\*fj\b", code) is not None


def decode(rel, code, span):
    b = code[span[0]:span[1]]
    if is_sjis(rel, code, span):
        return b.decode("shift_jis", "replace")
    return b.decode("big5", "replace")


def iter_units(root):
    for rel, p in scripts.game_files(root):
        lines = open(p, "rb").read().split(b"\r\n")
        for ln0, raw in enumerate(lines):
            code, _ = scripts.split_comment(raw)
            for n, sp in enumerate(units_in_line(rel, code)):
                b = code[sp[0]:sp[1]]
                yield rel, ln0, n, sp, b, decode(rel, code, sp)


def uid(rel, ln0, n):
    return f"{rel}:{ln0 + 1}:{n}"


def h(b):
    return hashlib.sha1(b).hexdigest()[:12]


if __name__ == "__main__":
    if sys.argv[1] == "dump":
        with open(sys.argv[3], "w", encoding="utf-8", newline="\n") as fh:
            fh.write("id\tsha1\tsource\n")
            k = 0
            for rel, ln0, n, sp, b, t in iter_units(sys.argv[2]):
                fh.write(f"{uid(rel, ln0, n)}\t{h(b)}\t{t.replace(chr(9), ' ')}\n")
                k += 1
        print(f"{k} units -> {sys.argv[3]}", file=sys.stderr)
