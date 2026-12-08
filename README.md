# TV playlists

Free, legal TV channel lists for TiviMate, rebuilt and tested twice a month (1st and 16th) by GitHub Actions.

| Playlist | Link for TiviMate |
|---|---|
| Free TV (English) | `https://raw.githubusercontent.com/NBoafo/tv-playlists/main/free-tv.m3u` |
| Music and Sports | `https://raw.githubusercontent.com/NBoafo/tv-playlists/main/music-sports.m3u` |
| Ghana | `https://raw.githubusercontent.com/NBoafo/tv-playlists/main/ghana.m3u` |

Sources: [Free-TV/IPTV](https://github.com/Free-TV/IPTV) and [iptv-org](https://github.com/iptv-org/iptv) (public streams only). Music and Sports only takes sports from free ad-supported services (Pluto, Samsung TV Plus, Rakuten and similar) and official free channels.

The tests run from GitHub's servers in the US. Channels that refuse the US but are otherwise up are kept, since they may play from Ghana or with a VPN. For a check from home, run `clean-playlist.ps1` from the HomeTV repo on the laptop now and then.

To refresh right away: Actions tab, "Refresh playlists", Run workflow.
