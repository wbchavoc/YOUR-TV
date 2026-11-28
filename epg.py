
import re
import gzip
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path
from copy import deepcopy

ROOT = Path(__file__).resolve().parent

SOURCE = "https://epg.pw/xmltv/epg_US.xml.gz"

def normalize(value):
    return re.sub(r"[^a-z0-9]", "", value.lower())

playlist = (ROOT / "channels.m3u").read_text(
    encoding="utf-8"
)

channels = {}

for line in playlist.splitlines():
    if not line.startswith("#EXTINF:"):
        continue

    match = re.search(r'tvg-id="([^"]+)"', line)

    if match:
        channel_id = match.group(1)
        name = line.rsplit(",", 1)[-1].strip()
        channels[channel_id] = name

request = urllib.request.Request(
    SOURCE,
    headers={"User-Agent": "YOUR-TV/1.0"}
)

with urllib.request.urlopen(request, timeout=180) as response:
    data = response.read()

if data.startswith(b"\x1f\x8b"):
    data = gzip.decompress(data)

source = ET.fromstring(data)

guide = ET.Element(
    "tv",
    {"generator-info-name": "YOUR-TV"}
)

mapping = {}
matched = set()

for channel_id, name in channels.items():
    candidates = {
        normalize(channel_id),
        normalize(name)
    }

    for channel in source.findall("channel"):
        original_id = channel.get("id", "")

        names = {
            normalize(original_id)
        }

        for display in channel.findall("display-name"):
            if display.text:
                names.add(normalize(display.text))

        if not candidates.intersection(names):
            continue

        new_channel = deepcopy(channel)
        new_channel.set("id", channel_id)
        guide.append(new_channel)

        mapping.setdefault(original_id, []).append(channel_id)
        matched.add(channel_id)

        print(f"EPG FOUND: {name}")
        break

programmes = 0

for programme in source.findall("programme"):
    original_id = programme.get("channel")

    for channel_id in mapping.get(original_id, []):
        new_programme = deepcopy(programme)
        new_programme.set("channel", channel_id)
        guide.append(new_programme)
        programmes += 1

for channel_id, name in channels.items():
    if channel_id not in matched:
        print(f"EPG MISSING: {name}")

if not programmes:
    raise RuntimeError("No matching program listings found.")

ET.indent(guide, space="  ")

ET.ElementTree(guide).write(
    ROOT / "guide.xml",
    encoding="utf-8",
    xml_declaration=True
)

print(f"EPG channels: {len(matched)}/{len(channels)}")
print(f"Program listings: {programmes}")
