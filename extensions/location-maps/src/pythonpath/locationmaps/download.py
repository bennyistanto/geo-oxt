"""Boundary packs that are not on this computer yet: what they cost to download, and downloading them.

The catalogue (catalogue.json) lists every country with the size and SHA-256 of each pack file. Files come from the
address in catalogue["packs"]["base_url"] and are saved in the user's LibreOffice folder. Nothing is downloaded
without the person agreeing first: the dialogs ask, with the size, before calling fetch(). Standard library only.
"""
import hashlib
import os
import urllib.request
from pathlib import Path

from . import core

AGENT = "LibreOffice-LocationMaps"
CHUNK = 1 << 16


def countries(catalogue):
    return catalogue.get("countries", {})


def files(catalogue, iso):
    """{level: (file name, bytes, sha256)} of every pack of a country."""
    levels = countries(catalogue).get(iso, {}).get("levels", {})
    return {int(n): (f"{iso}_adm{n}.geojson.gz", v["bytes"], v["sha256"]) for n, v in levels.items() if v.get("sha256")}


def on_disk(packs, iso, level):
    try:
        core.pack_path(packs, iso, level)
        return True
    except FileNotFoundError:
        return False


def missing(catalogue, packs, iso):
    """{level: (file, bytes, sha256)} of the packs of a country that are listed but not on this computer."""
    return {n: f for n, f in files(catalogue, iso).items() if not on_disk(packs, iso, n)}


def size(catalogue, packs, isos):
    """Bytes to download for these countries."""
    return sum(f[1] for iso in isos for f in missing(catalogue, packs, iso).values())


def megabytes(n):
    """A size for people: 0.4, 2.3 or 15 (MB). Never 0."""
    mb = n / 1e6
    return f"{max(mb, 0.1):.1f}" if mb < 10 else f"{mb:.0f}"


def overlapping(catalogue, box):
    """Countries whose extent touches box (west, south, east, north), nearest first."""
    w, s, e, n = box
    cx, cy = (w + e) / 2, (s + n) / 2
    out = []
    for iso, c in countries(catalogue).items():
        b = c.get("bbox")
        if b and b[0] <= e and b[2] >= w and b[1] <= n and b[3] >= s:
            out.append((((b[0] + b[2]) / 2 - cx) ** 2 + ((b[1] + b[3]) / 2 - cy) ** 2, iso))
    return [iso for _, iso in sorted(out)]


def fetch(catalogue, packs, isos, folder, progress=None, opener=None):
    """Download the missing packs of these countries into folder. progress(done_bytes, total_bytes) after each chunk.

    Each file is written beside its final name and renamed only once its SHA-256 matches, so an interrupted download
    leaves nothing half-written behind. Raises OSError or ValueError with a message for people.
    """
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    base = catalogue["packs"]["base_url"]
    todo = [f for iso in isos for f in missing(catalogue, packs, iso).values()]
    total, done = sum(f[1] for f in todo), 0
    opener = opener or urllib.request.urlopen
    for name, length, sha in todo:
        part = folder / (name + ".part")
        digest = hashlib.sha256()
        try:
            with opener(urllib.request.Request(base + name, headers={"User-Agent": AGENT}), timeout=60) as r, part.open("wb") as out:
                while True:
                    chunk = r.read(CHUNK)
                    if not chunk:
                        break
                    out.write(chunk)
                    digest.update(chunk)
                    done += len(chunk)
                    if progress:
                        progress(min(done, total), total)
            if digest.hexdigest() != sha:
                raise ValueError(f"{name}: the downloaded file is not the expected one")
            os.replace(part, folder / name)
        finally:
            if part.exists():
                part.unlink()
    return total
