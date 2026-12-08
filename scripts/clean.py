#!/usr/bin/env python3
"""
Tests every channel in an M3U playlist and writes a copy with only the ones that answer.

Kept: links that answer with a video stream.
Kept too: links refused by country (HTTP 401/403/451). The server is up; they play from another
country, which is what the VPN is for.
Dropped: dead links, timeouts, web pages and YouTube links (TV players can't play those).

Usage: clean.py in.m3u out.m3u
"""
import concurrent.futures as cf
import re
import ssl
import sys
import urllib.error
import urllib.request

TIMEOUT = 10
WORKERS = 48
UA = "VLC/3.0.20 LibVLC/3.0.20"
PAGE_TYPES = ("text/html", "application/xhtml", "application/json")
CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE  # many free streams have expired certificates; players don't care


def read(path):
    header, entries, meta = [], [], []
    for line in open(path, encoding="utf-8", errors="replace").read().splitlines():
        s = line.strip()
        if not s:
            continue
        if s.startswith("#EXTM3U"):
            header.append(line)
        elif s.startswith("#"):
            meta.append(line)
        else:
            entries.append((meta, s))
            meta = []
    return header, entries


def check(entry):
    meta, url = entry
    if re.search(r"youtube\.com|youtu\.be", url) or not url.startswith("http"):
        return "dead"
    headers = {"User-Agent": UA}
    for m in meta:
        g = re.search(r"http-user-agent=(.+)$", m)
        if g:
            headers["User-Agent"] = g.group(1).strip()
        g = re.search(r"http-referrer=(.+)$", m)
        if g:
            headers["Referer"] = g.group(1).strip()
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=TIMEOUT, context=CTX) as r:
            ctype = (r.headers.get("Content-Type") or "").lower()
            if any(ctype.startswith(t) for t in PAGE_TYPES):
                return "dead"
            r.read(1024)  # make sure something actually comes back
            return "ok"
    except urllib.error.HTTPError as e:
        return "blocked" if e.code in (401, 403, 451) else "dead"
    except Exception:
        return "dead"


def main(src, dst):
    header, entries = read(src)
    with cf.ThreadPoolExecutor(WORKERS) as pool:
        results = list(pool.map(check, entries))
    out = header or ["#EXTM3U"]
    ok = blocked = 0
    for (meta, url), res in zip(entries, results):
        if res == "dead":
            continue
        out.extend(meta)
        out.append(url)
        if res == "ok":
            ok += 1
        else:
            blocked += 1
    with open(dst, "w", encoding="utf-8") as f:
        f.write("\n".join(out) + "\n")
    print("%s: %d of %d work, %d more refused by country (kept)" % (dst, ok, len(entries), blocked))


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
