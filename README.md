# CableBox OS Daily EPG Generator

Automated cloud EPG compiler for the Raspberry Pi CableBox setup.

### How it Works
1. Runs daily at 08:00 UTC (3:00 AM EST) via GitHub Actions.
2. Downloads multi-network XMLTV sources (Pluto, Samsung TV Plus, Plex, Roku, EPGTalk, epg.pw) and Reuters Now listings from Xumo.
3. Indexes and filters listings specifically for the master 248-channel IPTV lineup, which matches the connected Kodi box's current channel names.
4. Compiles and compresses the output into `epg.xml.gz` on the `release` branch.

The playlist's Tampa stream is **Tampa Bay 28+ News**, a continuous local news/weather stream, not the main ABC WFTS broadcast. Its separate EPG ID (`TampaBay28Plus.us`) gets a continuous "Tampa Bay 28+ News" listing because the available XMLTV sources do not provide a detailed 28+ schedule. The WFTS ABC network schedule remains separate.

Reuters Now uses Xumo's live schedule API, matched by its stable channel ID (`99951197`) and published under the playlist/XMLTV ID `ReutersNow.us`. The builder includes the seven-day schedule and removes entries repeated across overlapping API pages.

CNA, DW English, and France 24 receive continuous fallback listings whenever their source schedules have no programme extending beyond the build time. Available detailed source listings are preserved; the fallback prevents the guide from going blank between source updates.

The same builder can run on the Kodi box using `onboard_update_epg.py`. Its EPG updater service runs after Kodi startup and every six hours, generating `/storage/epg.xml.gz` from the active playlist and notifying the user when the update finishes. While playback is active, it leaves the stream running and clears guide scan markers for on-demand refresh. IPTV Simple can use that local file while GitHub continues publishing the cloud feed.

### Direct EPG Feed URL for Kodi:
```
https://raw.githubusercontent.com/andyeld/cablebox-epg/release/epg.xml.gz
```

The same feed can be used by the Raspberry Pi 3B and other Kodi boxes with the matching IPTV channel IDs.
