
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
    name = re.sub(r"\b\d{3,4}[pi]\b", "", name)
    return re.sub(r"[^a-z0-9]", "", name)


channels = json.loads(
    (ROOT / "channels.json").read_text(encoding="utf-8")
)

request = urllib.request.Request(
    SOURCE,
    headers={"User-Agent": "YOUR-TV/3.0"}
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


def score(entry):
    name, meta, url = entry
    text = meta.lower()

    quality = 0

    for resolution in (2160, 1080, 720, 576, 480, 432, 360):
        if re.search(rf"\b{resolution}[pi]\b", text):
            quality = resolution
            break

    return (
        int("geo-blocked" not in text),
        int("not 24/7" not in text),
        quality,
        int(".m3u8" in url.lower()),
        int(url.startswith("https://"))
    )


output = [
    f'#EXTM3U x-tvg-url="{GUIDE}" url-tvg="{GUIDE}"'
]

found = []
missing = []
used_urls = set()

for channel in channels:
    name = channel["name"]
    group = channel["group"]

    matches = [
        entry for entry in entries
        if normalize(entry[0]) == normalize(name)
        and entry[2] not in used_urls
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
    used_urls.add(url)
    found.append(name)

    print(f"FOUND: {name} -> {original_name}")

print("-" * 50)
print(f"Included: {len(found)}/{len(channels)}")
print(f"Unique streams: {len(used_urls)}")

if missing:
    print("Missing channels:")

    for name in missing:
        print(f" - {name}")

    raise RuntimeError(
        "Incomplete playlist. Previous playlist preserved."
    )

destination = ROOT / "channels.m3u"
temporary = ROOT / "channels.m3u.tmp"

temporary.write_text(
    "\n".join(output) + "\n",
    encoding="utf-8"
)

temporary.replace(destination)

print("Playlist successfully generated.")
