"""Downloading packs: sizes, what is missing, checksums, and nothing half-written left behind. No network."""
import gzip
import hashlib
import io
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src" / "pythonpath"))
from locationmaps import download  # noqa: E402

PACK = gzip.compress(json.dumps({"type": "FeatureCollection", "features": []}).encode())


def catalogue(sha=None):
    entry = {"bytes": len(PACK), "sha256": sha or hashlib.sha256(PACK).hexdigest(), "units": 1, "name": None}
    return {"packs": {"base_url": "https://example.test/packs/"},
            "countries": {"aaa": {"name": "A", "bbox": [10, -5, 20, 5], "levels": {"0": entry, "1": dict(entry, name="Province")}},
                          "bbb": {"name": "B", "bbox": [30, 0, 40, 10], "levels": {"0": entry}}}}


class Server:
    """Stands in for urllib.request.urlopen."""

    def __init__(self, body=PACK):
        self.body, self.asked = body, []

    def __call__(self, request, timeout=None):
        self.asked.append(request.full_url)
        assert request.get_header("User-agent") == download.AGENT
        return io.BytesIO(self.body)


def test_missing_and_size(tmp_path):
    cat = catalogue()
    (tmp_path / "aaa_adm0.geojson.gz").write_bytes(PACK)
    assert set(download.missing(cat, [tmp_path], "aaa")) == {1}
    assert download.size(cat, [tmp_path], ["aaa", "bbb"]) == 2 * len(PACK)
    assert download.missing(cat, [tmp_path], "zzz") == {}


def test_megabytes_reads_well():
    assert download.megabytes(0) == "0.1" and download.megabytes(2_345_000) == "2.3" and download.megabytes(15_400_000) == "15"


def test_overlapping_countries_nearest_first():
    cat = catalogue()
    assert download.overlapping(cat, (15, 0, 35, 4)) == ["aaa", "bbb"]
    assert download.overlapping(cat, (31, 1, 32, 2)) == ["bbb"]
    assert download.overlapping(cat, (-50, -50, -40, -40)) == []


def test_fetch_saves_checked_files_and_reports_progress(tmp_path):
    cat, server, seen = catalogue(), Server(), []
    total = download.fetch(cat, [tmp_path], ["aaa"], tmp_path, progress=lambda d, t: seen.append((d, t)), opener=server)
    assert total == 2 * len(PACK) and seen[-1] == (total, total)
    assert server.asked == ["https://example.test/packs/aaa_adm0.geojson.gz", "https://example.test/packs/aaa_adm1.geojson.gz"]
    assert sorted(p.name for p in tmp_path.iterdir()) == ["aaa_adm0.geojson.gz", "aaa_adm1.geojson.gz"]
    assert download.missing(cat, [tmp_path], "aaa") == {}


def test_a_wrong_file_is_not_kept(tmp_path):
    with pytest.raises(ValueError, match="not the expected one"):
        download.fetch(catalogue(), [tmp_path], ["bbb"], tmp_path, opener=Server(b"something else"))
    assert list(tmp_path.iterdir()) == []


def test_a_broken_connection_leaves_nothing(tmp_path):
    class Broken(io.BytesIO):
        def read(self, n=-1):
            raise OSError("connection reset")

    with pytest.raises(OSError):
        download.fetch(catalogue(), [tmp_path], ["bbb"], tmp_path, opener=lambda r, timeout=None: Broken())
    assert list(tmp_path.iterdir()) == []
