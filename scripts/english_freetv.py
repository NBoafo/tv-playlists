#!/usr/bin/env python3
"""
Keeps only the English-language parts of the Free-TV playlist: UK, USA, Canada, Ireland,
Australia, the international News group and English movies.

Usage: english_freetv.py in.m3u8 out.m3u8
"""
import sys

import re

# Free-TV marks country-locked channels with Ⓖ. The VPN is a US one, so channels locked to
# anywhere else (BBC is UK-only) go in their own "UK (VPN)" folder until there's a UK tunnel.
VPN_COUNTRY = "US"
MARKS = re.compile(r"\s*[\u24b6-\u24e9]")  # the circled letters Free-TV puts in names

KEEP = {"UK", "USA", "Canada", "Ireland", "Australia", "News", "VOD Movies (EN)", "New Zealand"}


def main(src, dst):
    lines = open(src, encoding="utf-8").read().splitlines()
    out, keep, n = [], False, 0
    for line in lines:
        if line.startswith("#EXTM3U"):
            out.append(line)
        elif line.startswith("#EXTINF"):
            g = line.split('group-title="', 1)
            group = g[1].split('"', 1)[0] if len(g) > 1 else ""
            keep = group in KEEP
            country = (re.search(r'tvg-country="([^"]*)"', line) or [None, ""])[1]
            if keep:
                head, name = line.rsplit(",", 1)
                if "\u24bc" in line and country != VPN_COUNTRY:
                    # Locked to a country the VPN can't reach yet (BBC is UK-only): its own folder.
                    label = {"GB": "UK", "AU": "Australia", "CA": "Canada", "IE": "Ireland", "NZ": "New Zealand"}.get(country, country or "Other")
                    head = re.sub(r'group-title="[^"]*"', 'group-title="%s (VPN)"' % label, head)
                out.append(head + "," + MARKS.sub("", name).strip())
        elif line.startswith("#"):
            if keep:
                out.append(line)
        elif line.strip():
            if keep:
                out.append(line)
                n += 1
            keep = False
    open(dst, "w", encoding="utf-8").write("\n".join(out) + "\n")
    print("%s: %d English channels" % (dst, n))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
