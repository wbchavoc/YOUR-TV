
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCE = "https://iptv-org.github.io/iptv/languages/eng.m3u"

GUIDE = "https://raw.githubusercontent.com/wbchavoc/YOUR-TV/main/guide.xml"

def normalize(name):
    name = re.sub(r"\([^)]*\)", "", name)
    return re.sub(r"[^a-z0-9]", "", name.lower())

with open(ROOT / "channels.json", encoding="utf-8") as f:
    channels = json.load(f)

aliases = {
    "NBC WPXI Pittsburgh": [
        "WPXI", "WPXI-DT1", "NBC Pittsburgh",
        "WPXI NBC", "WPXI-TV"
    ],
    "ACC Digital Network": [
        "ACCDN", "ACC Digital Network"
    ],
    "Fox Sports 1": ["FS1", "FOX Sports 1"],
    "Fox Sports 2": ["FS2", "FOX Sports 2"],
    "Big Ten Network": ["BTN", "Big Ten Network"],
    "ESPNU": ["ESPNU", "ESPN U"],
    "truTV": ["truTV", "truTV East"],
    "truTV West": ["truTV West", "truTV Pacific"],
    "Starz West": ["Starz West", "Starz Pacific"],
    "Game Show Network": [
        "GSN", "Game Show Network",
        "Game Show Network East"
    ],
    "Adult Swim West": [
        "Adult Swim West", "Adult Swim Pacific"
    ],
    "BBC Drama US": ["BBC Drama", "BBC Drama US"]
}

request = urllib.request.Request(
    SOURCE,
    headers={"User-Agent": "YOUR-TV/1.0"}
)

with urllib.request.urlopen(request, timeout=120) as response:
    playlist = response.read().decode("utf-8-sig")

entries = []
metadata = None

for line in playlist.splitlines():
    line = line.strip()

    if line.startswith("#EXTINF:"):
        metadata = line

    elif line.startswith(("https://", "http://")) and metadata:
        name = metadata.rsplit(",", 1)[-1].strip()
        entries.append((name, metadata, line))
        metadata = None

output = [
    f'#EXTM3U x-tvg-url="{GUIDE}" url-tvg="{GUIDE}"'
]

found = []
missing = []

for channel in channels:
    name = channel["name"]
    group = channel["group"]

    accepted = {
        normalize(n)
        for n in [name] + aliases.get(name, [])
    }

    matches = [
        entry for entry in entries
        if normalize(entry[0]) in accepted
    ]

    if not matches:
        missing.append(name)
        continue

    def score(entry):
        text = entry[1].lower()
        return (
            int(".m3u8" in entry[2].lower()),
            int("1080p" in text),
            int("720p" in text),
            int(entry[2].startswith("https://"))
        )

    _, meta, url = max(matches, key=score)

    meta = meta.rsplit(",", 1)[0]
    meta = re.sub(r'\s+tvg-name="[^"]*"', "", meta)
    meta = re.sub(r'\s+group-title="[^"]*"', "", meta)

    meta += f' tvg-name="{name}"'
    meta += f' group-title="{group}",{name}'

    output.extend([meta, url])
    found.append(name)

if not found:
    raise RuntimeError("No matching channels found.")

(ROOT / "channels.m3u").write_text(
    "\n".join(output) + "\n",
    encoding="utf-8"
)

print(f"Included: {len(found)}/{len(channels)}")

for name in found:
    print(f"FOUND: {name}")

for name in missing:
    print(f"MISSING: {name}")
