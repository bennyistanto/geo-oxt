"""Fetch chosen admin levels of a COD-AB shapefile from HDX, without downloading the whole zip.

    python fetch_cod.py zmb OUT_DIR --levels 0 1 2 3

Standard library only. Each zip member is read with one HTTP range request and checked against its CRC.
Keep OUT_DIR outside the repository: the source files are large.
"""
import argparse
import io
import json
import re
import struct
import urllib.request
import zipfile
import zlib
from pathlib import Path

UA = {"User-Agent": "geo-oxt-boundary-pack-builder/0.1"}
PARTS = ("shp", "shx", "dbf", "prj", "cpg")


def get(url, start=None, end=None):
    headers = dict(UA)
    if start is not None:
        headers["Range"] = f"bytes={start}-{end}"
    with urllib.request.urlopen(urllib.request.Request(url, headers=headers), timeout=300) as r:
        if start is not None and r.status != 206:
            raise RuntimeError(f"server ignored the range request: {url}")
        return r.read(), r


class RemoteIndex(io.RawIOBase):
    """Seekable view of a remote file, used only to read the zip index."""

    def __init__(self, url):
        _, r = get(url, 0, 0)
        self.url, self.size, self.pos, self.got = r.url, int(r.headers["Content-Range"].split("/")[1]), 0, 0

    def seekable(self):
        return True

    def tell(self):
        return self.pos

    def seek(self, off, whence=0):
        self.pos = off + (0, self.pos, self.size)[whence]
        return self.pos

    def read(self, n=-1):
        end = self.size if n is None or n < 0 else min(self.size, self.pos + n)
        if end <= self.pos:
            return b""
        data, _ = get(self.url, self.pos, end - 1)
        self.pos += len(data)
        self.got += len(data)
        return data


def member(remote, info):
    """Read one zip member: local header plus data in a single request."""
    slack = 30 + len(info.filename.encode()) + 1024  # the local extra field can differ from the index
    end = min(remote.size, info.header_offset + slack + info.compress_size) - 1
    raw, _ = get(remote.url, info.header_offset, end)
    remote.got += len(raw)
    if raw[:4] != b"PK\3\4":
        raise RuntimeError(f"bad local header for {info.filename}")
    name_len, extra_len = struct.unpack("<HH", raw[26:30])
    body = raw[30 + name_len + extra_len:][:info.compress_size]
    data = zlib.decompress(body, -15) if info.compress_type == zipfile.ZIP_DEFLATED else body
    if zlib.crc32(data) != info.CRC or len(data) != info.file_size:
        raise RuntimeError(f"checksum mismatch for {info.filename}")
    return data


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("iso3")
    ap.add_argument("out", type=Path)
    ap.add_argument("--levels", type=int, nargs="+", default=[0, 1, 2, 3])
    a = ap.parse_args()
    iso = a.iso3.lower()
    meta = json.loads(get(f"https://data.humdata.org/api/3/action/package_show?id=cod-ab-{iso}")[0])["result"]
    res = next(x for x in meta["resources"] if x["format"] == "SHP")
    remote = RemoteIndex(res["url"])
    a.out.mkdir(parents=True, exist_ok=True)
    want = re.compile(rf"{iso}_admin([{''.join(map(str, a.levels))}])\.({'|'.join(PARTS)})$")
    for info in zipfile.ZipFile(remote).infolist():
        name = info.filename.rsplit("/", 1)[-1]
        if want.fullmatch(name):
            (a.out / name).write_bytes(member(remote, info))
            print(f"  {name:20} {info.file_size / 1e6:8.2f} MB")
    (a.out / "source.json").write_text(json.dumps({
        "dataset": f"https://data.humdata.org/dataset/{meta['name']}", "title": meta["title"],
        "source": meta.get("dataset_source"), "license": meta.get("license_title"),
        "dataset_date": meta.get("dataset_date"), "last_modified": meta.get("last_modified"),
        "caveats": meta.get("caveats"), "file": res["name"]}, indent=1), "utf8")
    print(f"transferred {remote.got / 1e6:.1f} MB of a {remote.size / 1e6:.1f} MB zip")


if __name__ == "__main__":
    main()
