
import json
import re
import urllib.request
from pathlib import Path

ROOT = Path(__file__).resolve().parent

SOURCE = "https://iptv-org.github.io/iptv/languages/eng.m3u"

GUIDE = "https://raw.githubusercontent.com/wbchavoc/YOUR-TV/main/guide.xml"

def normalize(name):
    name = name.lower()
    name = re.sub(r"\[[^\]]*\]", "", name)
    name = re.sub(r"\([^)]*\)", "", name)
    name = re.sub(
        r"\b(united states|1080p|720p|480p|2160p|hd|fhd|uhd)\b",
        "",
        name
    )
    return re.sub(r"[^a-z0-9]", "", name)

aliases = {
    "ACC Digital Network": ["ACCDN"],
    "Adult Swim West": ["Adult Swim Pacific"],
    "BBC Drama US": ["BBC Drama US", "BBC Drama"],
    "Big Ten Network": ["BTN"],
    "ESPN HD": ["ESPN", "ESPN HD United States"],
    "ESPN2": ["ESPN 2", "ESPN2 United States"],
    "ESPNU HD": ["ESPNU", "ESPN U", "ESPNU HD"],
    "Food Network": ["Food Network United States"],
    "Fox Sports 1": ["FS1"],
    "Fox Sports 2": ["FS2"],
    "Game Show Network": ["GSN", "Gameshow Network"],
    "NBC WPXI": [
        "WPXI", "WPXI-DT1", "WPXI-TV",
        "NBC WPXI Pittsburgh", "NBC Pittsburgh",
        "WPXI NBC"
    ],
    "Starz West": ["Starz Pacific"],
    "truTV": ["truTV East"],
    "truTV West": ["truTV Pacific"],
    "Anime x HIDIVE": ["Anime x HIDIVE"],
    "AWE": ["A Wealth of Entertainment"],
    "Reelz": ["REELZ", "ReelzChannel"],
    "NFL Channel": ["NFL Channel"],
    "Boomerang": ["Boomerang US"],
    "Nicktoons": ["Nicktoons United States"]
}

channels = json.loads(
    (ROOT / "channels.json").read_text(encoding="utf-8")
)

request = urllib.request.Request(
    SOURCE,
    headers={"User-Agent": "YOUR-TV/2.0"}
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

def score(entry):
    name, meta, url = entry
    text = meta.lower()

    quality = 0

    if "1080p" in text:
        quality = 3
    elif "720p" in text:
        quality = 2
    elif "480p" in text:
        quality = 1

    return (
        int(".m3u8" in url.lower()),
        int("geoblocked" not in text),
        int("not 24/7" not in text),
        quality,
        int(url.startswith("https://"))
    )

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
        print(f"MISSING: {name}")
        continue

    original_name, meta, url = max(matches, key=score)

    meta = meta.rsplit(",", 1)[0]

    meta = re.sub(r'\s+tvg-name="[^"]*"', "", meta)
    meta = re.sub(r'\s+group-title="[^"]*"', "", meta)

    if not re.search(r'tvg-id="[^"]+"', meta):
        meta = re.sub(r'\s+tvg-id="[^"]*"', "", meta)
        meta += f' tvg-id="{normalize(name)}.us"'

    meta += f' tvg-name="{name}"'
    meta += f' group-title="{group}",{name}'

    output.extend([meta, url])
    found.append(name)

    print(f"FOUND: {name} -> {original_name}")

print(f"Included: {len(found)}/{len(channels)}")

if missing:
    print("Missing channels:")
    for name in missing:
        print(f" - {name}")

    raise RuntimeError(
        "Incomplete playlist. Previous playlist preserved."
    )

(ROOT / "channels.m3u").write_text(
    "\n".join(output) + "\n",
    encoding="utf-8"
)

print("Playlist successfully generated.")
