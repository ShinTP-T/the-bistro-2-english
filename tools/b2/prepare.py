"""Build a clean, verified Bistro 2 game folder from your own copy of the Taiwanese release.

usage: python -I tools/b2/prepare.py <out-dir> <input> [<input> ...]

Inputs: a disc image (.img/.bin with raw 2352-byte sectors, or .iso), or a folder that is searched recursively (the
disc, an unpacked or an installed copy), and the publisher's free 2.1 update (bistro2.exe, 901,632 bytes; alone or in
one of the folders). Files are recognised by size + SHA-256 alone and written under the names in
manifests/b2_tw_world.csv. (The three sample restaurants have Chinese file names; the manifest gives them English ones.)
"""
import csv
import hashlib
import io
import os
import struct
import sys
from pathlib import Path

MANIFEST = Path(__file__).resolve().parents[2] / "manifests" / "b2_tw_world.csv"


def load_manifest():
    with open(MANIFEST, encoding="utf-8") as fh:
        return {r["path"]: (int(r["size"]), r["sha256"]) for r in csv.DictReader(fh)}


class Image:
    """The primary ISO 9660 tree of a disc image. The game's disc has wrong sizes and file entries on purpose (copy
    protection), so entries that don't fit in the image are skipped."""

    def __init__(self, path):
        self.f = open(path, "rb")
        head = self.f.read(16)
        sync = head[:12] == b"\0" + b"\xff" * 10 + b"\0"
        self.raw, self.skip = (2352, 24 if head[15] == 2 else 16) if sync else (2048, 0)
        self.sectors = os.path.getsize(path) // self.raw
        vd = self.read(16, 2048)
        if not vd or vd[:6] != b"\x01CD001":
            raise ValueError("not a CD image")
        self.files = []
        self._walk(*struct.unpack_from("<I4xI", vd, 158), "")

    def read(self, sector, size):
        n = -(-size // 2048)
        if sector + n > self.sectors:
            return None
        self.f.seek(sector * self.raw)
        b = self.f.read(n * self.raw)
        out = io.BytesIO()
        for i in range(n):
            out.write(b[i * self.raw + self.skip:i * self.raw + self.skip + 2048])
        return out.getvalue()[:size]

    def _walk(self, sector, size, prefix):
        d = self.read(sector, size) if size <= 4 << 20 else None
        p = 0
        while d and p < len(d):
            n = d[p]
            if n == 0:
                p = (p // 2048 + 1) * 2048
                continue
            s, z = struct.unpack_from("<I4xI", d, p + 2)
            nl = d[p + 32]
            name = d[p + 33:p + 33 + nl]
            if name not in (b"\0", b"\x01"):
                if d[p + 25] & 2:
                    self._walk(s, z, prefix + name.decode("latin-1") + "/")
                elif s + -(-z // 2048) <= self.sectors:
                    self.files.append((prefix + name.decode("latin-1"), s, z))
            p += n


def main():
    out, inputs = Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]]
    man = load_manifest()
    want = {}
    for rel, (size, sha) in man.items():
        want.setdefault(sha, []).append(rel)
    sizes = {s for s, _ in man.values()}
    got = set()
    if out.exists() and any(out.iterdir()):
        sys.exit("refusing to write into a folder that is not empty")

    def take(data):
        sha = hashlib.sha256(data).hexdigest()
        if sha in got or sha not in want:
            return
        got.add(sha)
        for rel in want[sha]:
            dst = out.joinpath(*rel.split("/"))
            dst.parent.mkdir(parents=True, exist_ok=True)
            with open(dst, "xb") as fh:
                fh.write(data)

    for inp in inputs:
        for p in ([inp] if inp.is_file() else sorted(q for q in inp.rglob("*") if q.is_file())):
            size = p.stat().st_size
            if size in sizes:
                take(p.read_bytes())
            elif p.suffix.lower() in (".img", ".bin", ".iso", ".mdf") and size > 20_000_000:
                try:
                    img = Image(p)
                except ValueError:
                    continue
                for _, s, z in img.files:
                    if z in sizes:
                        take(img.read(s, z))
    missing = sorted(rel for rel, (_, sha) in man.items() if sha not in got)
    if missing:
        print(f"ERROR: {len(missing)} of {len(man)} files missing or different, e.g. {missing[:5]}")
        if missing == ["bistro2.exe"]:
            print("The 2.1 update is missing: bistro2.exe, 901,632 bytes.")
        sys.exit(1)
    print(f"OK: {len(man)} verified files")


if __name__ == "__main__":
    main()
