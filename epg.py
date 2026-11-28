
import os
import re
import gzip
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCE = os.environ.get(
    "EPG_SOURCE",
    "https://epg.pw/xmltv/epg_US.xml.gz"
)

playlist = (ROOT / "channels.m3u").read_text(
    encoding="utf-8"
)

channel_ids = set(
    re.findall(r'tvg-id="([^"]+)"', playlist)
)

request = urllib.request.Request(
    SOURCE,
    headers={"User-Agent": "DYLIO-STREMIO/1.0"}
)

with urllib.request.urlopen(request, timeout=180) as response:
    data = response.read()

if data.startswith(b"\x1f\x8b"):
    data = gzip.decompress(data)

source = ET.fromstring(data)

guide = ET.Element(
    "tv",
    {"generator-info-name": "DYLIO-STREMIO"}
)

matched = set()
programmes = 0

for channel in source.findall("channel"):
    channel_id = channel.get("id")

    if channel_id in channel_ids:
        guide.append(channel)
        matched.add(channel_id)

for programme in source.findall("programme"):
    if programme.get("channel") in matched:
        guide.append(programme)
        programmes += 1

if not matched or not programmes:
    raise RuntimeError(
        "No matching EPG listings found."
    )

ET.indent(guide, space="  ")

ET.ElementTree(guide).write(
    ROOT / "guide.xml",
    encoding="utf-8",
    xml_declaration=True
)

print(f"EPG channels: {len(matched)}")
print(f"Program listings: {programmes}")

for channel_id in sorted(channel_ids - matched):
    print(f"MISSING EPG: {channel_id}")
