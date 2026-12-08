#!/usr/bin/env python3
"""
Man City's upcoming matches across the Premier League, Champions League, FA Cup and League Cup,
with who usually shows each competition in English-speaking countries. Writes city.json for
HomeTV's next-match card and kickoff reminders.

Fixtures come from ESPN's public schedule feed. Broadcasters are by competition (per country),
because free feeds don't say which exact channel a given match is on.

Usage: city.py out.json
"""
import datetime
import json
import sys
import urllib.request

TEAM = "382"  # Manchester City on ESPN
LEAGUES = {
    "eng.1": "Premier League",
    "uefa.champions": "Champions League",
    "eng.fa": "FA Cup",
    "eng.league_cup": "League Cup",
}
# Who usually has each competition, 2026-27, English commentary.
BROADCAST = {
    "Premier League": [
        ("UK", "Sky Sports or TNT Sports"),
        ("Ireland", "Sky Sports or Premier Sports"),
        ("US", "NBC, Peacock or USA Network"),
        ("Australia", "Stan Sport"),
    ],
    "Champions League": [
        ("UK", "TNT Sports or Prime Video"),
        ("Ireland", "Prime Video, Virgin Media or Premier Sports"),
        ("US", "Paramount+ or CBS"),
        ("Canada", "DAZN"),
        ("Australia", "Stan Sport"),
    ],
    "FA Cup": [
        ("UK", "BBC or ITV"),
        ("US", "ESPN+"),
    ],
    "League Cup": [
        ("UK", "Sky Sports"),
        ("US", "Paramount+"),
    ],
}


def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0 HomeTV"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)


def logo(team):
    for l in team.get("logos") or []:
        if l.get("href"):
            return l["href"]
    return team.get("logo")


def colour(team, fallback):
    """The club's main colour as 6 hex digits; its second colour when the main one is near white."""
    c = (team.get("color") or "").strip("#")
    alt = (team.get("alternateColor") or "").strip("#")
    if len(c) == 6 and int(c[0:2], 16) + int(c[2:4], 16) + int(c[4:6], 16) > 690 and len(alt) == 6:
        c = alt
    return c if len(c) == 6 else fallback


def parse_date(s):
    s = s.replace("Z", "+00:00")
    if len(s) == 22 and s[16] == "+":  # 2026-10-31T15:00+00:00 (no seconds)
        s = s[:16] + ":00" + s[16:]
    return datetime.datetime.fromisoformat(s)


def main(out):
    now = datetime.datetime.now(datetime.timezone.utc)
    matches, seen = [], set()
    for slug, comp in LEAGUES.items():
        try:
            data = get("https://site.api.espn.com/apis/site/v2/sports/soccer/%s/teams/%s/schedule?fixture=true" % (slug, TEAM))
        except Exception as e:
            print("skipped", comp, e)
            continue
        for ev in data.get("events") or []:
            try:
                when = parse_date(ev["date"])
                if when < now - datetime.timedelta(hours=3):
                    continue
                c = ev["competitions"][0]
                teams = {x.get("homeAway"): x["team"] for x in c["competitors"]}
                home, away = teams.get("home"), teams.get("away")
                if not home or not away or ev["id"] in seen:
                    continue
                seen.add(ev["id"])
                matches.append({
                    "id": ev["id"],
                    "competition": comp,
                    "home": home.get("shortDisplayName") or home.get("displayName"),
                    "away": away.get("shortDisplayName") or away.get("displayName"),
                    "homeLogo": logo(home),
                    "awayLogo": logo(away),
                    "homeColor": colour(home, "6CABDD"),
                    "awayColor": colour(away, "8A8F99"),
                    "kickoff": int(when.timestamp() * 1000),
                    "venue": ((c.get("venue") or {}).get("fullName")),
                    "broadcast": [{"country": a, "where": b} for a, b in BROADCAST.get(comp, [])],
                })
            except Exception as e:
                print("bad event", e)
    matches.sort(key=lambda m: m["kickoff"])
    with open(out, "w", encoding="utf-8") as f:
        json.dump({"updated": int(now.timestamp() * 1000), "matches": matches[:10]}, f, indent=1)
    print("%d upcoming City matches" % len(matches))
    for m in matches[:5]:
        print(" ", datetime.datetime.fromtimestamp(m["kickoff"] / 1000, datetime.timezone.utc).strftime("%a %d %b %H:%M"),
              m["home"], "v", m["away"], "-", m["competition"])


if __name__ == "__main__":
    main(sys.argv[1])
