#!/usr/bin/env python3
"""
Ghana channels from iptv-org, tidied for TiviMate: one "Ghana" group, channel logos added,
quality tags like (720p) taken off the names.

Usage: ghana.py gh.m3u logos.csv out.m3u
"""
import csv
import re
import sys


def main(src, logos_csv, dst):
    logos = {}
    with open(logos_csv, encoding="utf-8") as f:
        for r in csv.DictReader(f):
            logos.setdefault(r["channel"], r["url"])
    out, n = ["#EXTM3U"], 0
    lines = open(src, encoding="utf-8").read().splitlines()
    for i, line in enumerate(lines):
        if not line.startswith("#EXTINF") or i + 1 >= len(lines):
            continue
        url = lines[i + 1].strip()
        if not url.startswith("http"):
            continue
        name = re.sub(r"\s*\((\d+p|\d+i)\)|\s*\[[^\]]*\]", "", line.split(",", 1)[-1]).strip()
        m = re.search(r'tvg-id="([^"]*)"', line)
        tid = (m.group(1) if m else "").split("@")[0]
        attrs = 'tvg-id="%s" tvg-name="%s"' % (tid, name)
        if tid in logos:
            attrs += ' tvg-logo="%s"' % logos[tid]
        out.append('#EXTINF:-1 %s group-title="Ghana",%s' % (attrs, name))
        out.append(url)
        n += 1
    open(dst, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("%s: %d Ghana channels" % (dst, n))


if __name__ == "__main__":
    main(*sys.argv[1:4])
