# CableBox OS Daily EPG Generator

Automated cloud EPG compiler for the Raspberry Pi CableBox setup.

### How it Works
1. Runs daily at 08:00 UTC (3:00 AM EST) via GitHub Actions.
2. Downloads multi-network XMLTV sources (Pluto, Samsung TV Plus, Plex, Roku, EPGTalk, epg.pw).
3. Indexes and filters listings specifically for the master 248-channel IPTV lineup, which matches the connected Kodi box's current channel names.
4. Compiles and compresses the output into `epg.xml.gz` on the `release` branch.

The playlist's Tampa stream is **Tampa Bay 28+ News**, a continuous local news/weather stream, not the main ABC WFTS broadcast. Its separate EPG ID (`TampaBay28Plus.us`) gets a continuous "Tampa Bay 28+ News" listing because the available XMLTV sources do not provide a detailed 28+ schedule. The WFTS ABC network schedule remains separate.

### Direct EPG Feed URL for Kodi:
```
https://raw.githubusercontent.com/andyeld/cablebox-epg/release/epg.xml.gz
```

The same feed can be used by the Raspberry Pi 3B and other Kodi boxes with the matching IPTV channel IDs.
