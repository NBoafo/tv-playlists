#!/usr/bin/env python3
"""
Builds one small TV guide (epg.xml.gz) covering only the channels in our playlists.

For each channel it finds the guide entry by its tvg-id, or failing that by name (that's what
fixes channels like Bloomberg, whose ids differ between the playlist and the guide), then
points the playlist at the guide's id. Keeps the next 3 days of programmes.

Usage: epg.py guides_dir out.xml.gz playlist.m3u [playlist.m3u ...]
The playlists are rewritten in place.
"""
import datetime
import glob
import gzip
import re
import sys
import xml.etree.ElementTree as ET

GUIDE_URL = "https://raw.githubusercontent.com/NBoafo/tv-playlists/main/epg.xml.gz"
DROP = re.compile(r"\b(hd|uhd|4k|fhd|sd|tv|television|channel|us|uk|usa|europe|international|intl|global|english|en)\b")


def norm(name):
    n = (name or "").lower().replace("&", "and")
    n = re.sub(r"\(.*?\)|\[.*?\]", " ", n)
    n = DROP.sub(" ", n)
    return re.sub(r"[^a-z0-9]", "", n)


def load_guides(folder):
    now = datetime.datetime.now(datetime.timezone.utc).replace(tzinfo=None)
    start = (now - datetime.timedelta(hours=6)).strftime("%Y%m%d%H%M%S")
    end = (now + datetime.timedelta(days=3)).strftime("%Y%m%d%H%M%S")
    chans, by_name, progs = {}, {}, {}
    for path in sorted(glob.glob(folder + "/*.xml.gz")):
        try:
            for _, el in ET.iterparse(gzip.open(path)):
                if el.tag == "channel":
                    cid = el.get("id")
                    if cid and cid not in chans:
                        chans[cid] = el
                        for d in el.findall("display-name"):
                            if len(norm(d.text)) >= 3:
                                by_name.setdefault(norm(d.text), []).append(cid)
                        if len(norm(cid.split(".")[0])) >= 3:
                            by_name.setdefault(norm(cid.split(".")[0]), []).append(cid)
                    else:
                        el.clear()
                elif el.tag == "programme":
                    # Only the next 3 days are kept, so memory stays small.
                    if el.get("stop", "")[:14] >= start and el.get("start", "")[:14] <= end:
                        progs.setdefault(el.get("channel"), []).append(el)
        except Exception as e:
            print("skipped", path, e)
    return chans, by_name, progs


def pick(ids, country):
    if not ids:
        return None
    for cid in ids:
        if country and cid.lower().endswith("." + country):
            return cid
    for pref in ("us", "uk"):
        for cid in ids:
            if cid.lower().endswith("." + pref):
                return cid
    return ids[0]


def main(folder, out, playlists):
    chans, by_name, progs = load_guides(folder)
    used, matched, total = set(), 0, 0
    for pl in playlists:
        lines = open(pl, encoding="utf-8").read().splitlines()
        for i, line in enumerate(lines):
            if line.startswith("#EXTM3U"):
                lines[i] = '#EXTM3U x-tvg-url="%s"' % GUIDE_URL
                continue
            if not line.startswith("#EXTINF"):
                continue
            total += 1
            tid = (re.search(r'tvg-id="([^"]*)"', line) or [None, ""])[1]
            name = (re.search(r'tvg-name="([^"]*)"', line) or [None, ""])[1] or line.split(",", 1)[-1]
            nm, shown = norm(name), norm(line.split(",", 1)[-1])
            # Same channel name in several countries (Bloomberg US, UK, Australia): prefer this channel's country.
            country = (re.search(r'tvg-country="([^"]*)"', line) or [None, ""])[1].lower()
            country = {"gb": "uk"}.get(country, country) or (tid.rsplit(".", 1)[-1].lower() if "." in tid else "")
            cid = tid if tid in chans else pick(by_name.get(nm) if len(nm) >= 3 else None, country) \
                or pick(by_name.get(shown) if len(shown) >= 3 else None, country)
            if not cid:
                continue
            matched += 1
            used.add(cid)
            if cid != tid:
                if 'tvg-id="' in line:
                    line = re.sub(r'tvg-id="[^"]*"', 'tvg-id="%s"' % cid, line)
                else:
                    line = line.replace("#EXTINF:-1", '#EXTINF:-1 tvg-id="%s"' % cid, 1)
                lines[i] = line
        open(pl, "w", encoding="utf-8").write("\n".join(lines) + "\n")

    root = ET.Element("tv", {"generator-info-name": "tv-playlists"})
    for cid in sorted(used):
        root.append(chans[cid])
    n = 0
    for cid in sorted(used):
        for p in progs.get(cid, []):
            root.append(p)
            n += 1
    with gzip.open(out, "wb") as f:
        ET.ElementTree(root).write(f, encoding="utf-8", xml_declaration=True)
    print("guide: %d of %d channels matched, %d programmes" % (matched, total, n))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
