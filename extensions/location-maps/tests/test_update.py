"""LibreOffice's update check: update.xml must offer the version that is built, for the same extension."""
import re
import sys
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import build_oxt  # noqa: E402

D, HREF = "{http://openoffice.org/extensions/description/2006}", "{http://www.w3.org/1999/xlink}href"
ours, offer = ET.parse(ROOT / "src" / "description.xml").getroot(), ET.parse(ROOT / "update.xml").getroot()


def test_update_file_is_the_one_the_build_writes():
    version = ours.find(D + "version").get("value")
    assert (ROOT / "update.xml").read_text("utf8") == build_oxt.update_file(version)


def test_update_file_names_this_extension_version_and_requirement():
    for tag in ("identifier", "version"):
        assert offer.find(D + tag).get("value") == ours.find(D + tag).get("value")
    assert [e.attrib for e in offer.find(D + "dependencies")] == [e.attrib for e in ours.find(D + "dependencies")]


def test_addresses_are_https():  # LibreOffice skips any other without a message
    links = [e.get(HREF) for root in (ours, offer) for e in root.iter(D + "src") if not e.get(HREF).startswith("description-")]
    assert len(links) == 3 and all(u.startswith("https://") for u in links)


def test_download_is_the_release_of_this_version():
    version = offer.find(D + "version").get("value")
    assert re.search(rf"/download/location-maps-{re.escape(version)}/location-maps-{re.escape(version)}\.oxt$",
                     offer.find(f"{D}update-download/{D}src").get(HREF))
