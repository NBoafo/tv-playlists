#!/usr/bin/env python3
"""
Builds a legal, free Music and Sports playlist for TiviMate from the iptv-org lists
(public streams only: Pluto, Samsung TV Plus, Rakuten, Red Bull TV, broadcasters' own feeds).

English-speaking countries plus Ghana, Nigeria, South Africa and Kenya. Run tools/clean-playlist.ps1
on the result afterwards: it drops dead links and anything geo-blocked from Ghana.

Usage:
  python3 build_music_sports.py <iptv-org streams folder> <channels.csv> <logos.csv> <out.m3u>
"""
import csv, os, re, sys

COUNTRIES = ("uk", "us", "ca", "au", "ie", "nz", "gh", "ng", "za", "ke", "int")
EPG = ", ".join("https://epgshare01.online/epgshare01/epg_ripper_%s.xml.gz" % s for s in (
    "UK1", "US1", "US_SPORTS1", "CA1", "AU1", "IE1", "ZA1", "NG1", "KE1",
    "PLEX1", "RAKUTEN_EN1", "DISTROTV1", "RALLY_TV1", "DELUXEMUSIC1"))
WANT = {"music": "Music", "sports": "Sports"}
SKIP_NAME = re.compile(r"geo-blocked|\bradio\b|betting|casino|poker|draftkings", re.I)
# Sports only from free ad-supported services (Pluto, Samsung TV Plus, Rakuten, Plex, Roku...) or
# official free channels, so no restreamed paid sports networks slip in.
FAST = ("pluto", "samsung", "rakuten", "plex", "roku", "vizio", "xumo", "tubi", "stirr", "distro", "lg", "redbox", "local")
OK_SPORTS = re.compile(r"fifa\+|eurovision sport|red bull|real madrid|olympic|world rugby|nhra|pga|wsl|tennis channel 2|bein sports xtra", re.I)


def main(streams, channels_csv, logos_csv, out):
    cats = {}
    with open(channels_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            if r.get("is_nsfw", "").upper() == "TRUE":
                continue
            cats[r["id"]] = set(c.strip() for c in r["categories"].split(";") if c.strip())
    logos = {}
    with open(logos_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            logos.setdefault(r["channel"], r["url"])

    seen, rows = set(), []
    for fn in sorted(os.listdir(streams)):
        country = fn.split(".")[0].split("_")[0]
        if not fn.endswith(".m3u"):
            continue
        lines = open(os.path.join(streams, fn), encoding="utf-8").read().splitlines()
        for i, line in enumerate(lines):
            if not line.startswith("#EXTINF") or i + 1 >= len(lines):
                continue
            url = lines[i + 1].strip()
            if not url.startswith("http"):
                continue
            name = line.split(",", 1)[-1].strip()
            m = re.search(r'tvg-id="([^"]*)"', line)
            tid = (m.group(1) if m else "").split("@")[0]
            c = cats.get(tid, set())
            redbull = "red bull" in name.lower()
            group = None
            for k, g in WANT.items():
                if k in c:
                    group = g
            if redbull:
                group = "Sports"
            if group is None or (country not in COUNTRIES and not redbull):
                continue
            if SKIP_NAME.search(name):
                continue
            source = fn[:-4].split("_", 1)[1] if "_" in fn[:-4] else ""
            if group == "Sports" and not (source in FAST or OK_SPORTS.search(name)):
                continue
            key = tid or re.sub(r"\W+", "", name.lower())
            if key in seen:
                continue
            seen.add(key)
            clean = re.sub(r"\s*\((\d+p|\d+i)\)", "", name)
            clean = re.sub(r"\s*\[Not 24/7\]", "", clean).strip()
            attrs = 'tvg-id="%s" tvg-name="%s"' % (tid, clean)
            if tid in logos:
                attrs += ' tvg-logo="%s"' % logos[tid]
            attrs += ' group-title="%s"' % group
            rows.append((group, clean.lower(), '#EXTINF:-1 %s,%s' % (attrs, clean), url))

    rows.sort()
    with open(out, "w", encoding="utf-8") as f:
        f.write('#EXTM3U x-tvg-url="%s"\n' % EPG)
        for _, _, inf, url in rows:
            f.write(inf + "\n" + url + "\n")
    print("%d channels (%d music, %d sports)" % (len(rows), sum(r[0] == "Music" for r in rows), sum(r[0] == "Sports" for r in rows)))


if __name__ == "__main__":
    main(*sys.argv[1:5])
