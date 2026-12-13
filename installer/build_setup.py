"""Compile the self-contained Setup EXE with Windows' own C# compiler (.NET Framework 4.x csc.exe; no SDK needed).
The patch JSON is embedded gzip-compressed as the resource "patch.json.gz".

usage: python -I installer/build_setup.py <patch.json> <out.exe>
"""
import gzip
import subprocess
import sys
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
# The movies' English lettering (made by tools/b2/movies.py), embedded as "movies.dat".
MOVIES = HERE.parent / "translation" / "b2" / "movies.dat"
# Compiled together. MovieConvert.cs, Indeo3.cs (LGPL-2.1), Video1Enc.cs and AviIO.cs are the movie converter
# (see docs/third_party.md); MovieHook.cs adapts it to Setup.
SOURCES = ["setup.cs", "SetupUI.cs", "DiscImage.cs", "MovieHook.cs", "MovieConvert.cs", "MovieEdits.cs",
           "Indeo3.cs", "Video1Enc.cs", "AviIO.cs"]
_WIN = Path(r"C:\Windows\Microsoft.NET")
FW = next((d for d in (_WIN / "Framework64" / "v4.0.30319", _WIN / "Framework" / "v4.0.30319") if (d / "csc.exe").exists()),
          _WIN / "Framework64" / "v4.0.30319")
REFS = ["System.dll", "System.Core.dll", "System.Drawing.dll", "System.Windows.Forms.dll", "System.Web.Extensions.dll",
        "System.IO.Compression.dll"]


def build(patch_json: Path, out: Path) -> Path:
    out.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory() as td:
        gz = Path(td) / "patch.json.gz"
        gz.write_bytes(gzip.compress(patch_json.read_bytes(), compresslevel=9, mtime=0))
        cmd = [str(FW / "csc.exe"), "/nologo", "/optimize+", "/warnaserror+", "/platform:anycpu", "/target:winexe",
               "/debug-", "/out:" + str(out), "/win32manifest:" + str(HERE / "setup.manifest"),
               "/resource:" + str(gz) + ",patch.json.gz",
               "/resource:" + str(MOVIES) + ",movies.dat"]
        cmd += ["/r:" + str(FW / r) for r in REFS]
        cmd += [str(HERE / s) for s in SOURCES]
        r = subprocess.run(cmd, capture_output=True, text=True)
    if r.returncode:
        raise SystemExit("csc failed:\n" + r.stdout + r.stderr)
    out.write_bytes(reproducible(out.read_bytes()))
    return out


def reproducible(b: bytes) -> bytes:
    """The .NET Framework csc has no /deterministic: it stamps the build time into the PE header and a random module
    id (MVID) into the metadata, the same id also as text in "<PrivateImplementationDetails>{...}". Replace them with
    values derived from the rest of the file, so the same sources always give the same Setup (release check)."""
    import hashlib
    import re
    import struct
    import uuid
    b = bytearray(b)
    pe = struct.unpack_from("<I", b, 0x3C)[0]
    struct.pack_into("<I", b, pe + 8, 0)                      # TimeDateStamp
    m = re.search(rb"<PrivateImplementationDetails>\{([0-9A-F-]{36})\}", b)
    if m is None:
        raise SystemExit("reproducible: no <PrivateImplementationDetails> id found")
    mvid = uuid.UUID(m.group(1).decode()).bytes_le
    at = [i for i in range(len(b)) if b.startswith(mvid, i)] if b.count(mvid) else []
    if len(at) != 1:
        raise SystemExit(f"reproducible: the module id occurs {len(at)} times (expected 1)")
    b[at[0]:at[0] + 16] = bytes(16)
    b[m.start(1):m.end(1)] = b"0" * 36
    new = uuid.UUID(bytes=hashlib.sha256(bytes(b)).digest()[:16], version=4)
    b[at[0]:at[0] + 16] = new.bytes_le
    b[m.start(1):m.end(1)] = str(new).upper().encode("ascii")
    return bytes(b)



if __name__ == "__main__":
    print(build(Path(sys.argv[1]), Path(sys.argv[2])))
