# CableBox OS Daily EPG Generator

Automated cloud EPG compiler for the Raspberry Pi CableBox setup.

### How it Works
1. Runs daily at 08:00 UTC (3:00 AM EST) via GitHub Actions.
2. Downloads multi-network XMLTV sources (Pluto, Samsung TV Plus, Plex, Roku, EPGTalk, epg.pw).
3. Indexes and filters listings specifically for the master 248-channel IPTV lineup, which matches the connected Kodi box's current channel names.
4. Compiles and compresses the output into `epg.xml.gz` on the `release` branch.

WFTS (ABC 28 Tampa Bay, XMLTV ID `468990`) source times are 13 hours ahead of Tampa wall time. The builder converts the corrected local schedule to UTC, accounting for Eastern Time daylight saving.

### Direct EPG Feed URL for Kodi:
```
https://raw.githubusercontent.com/andyeld/cablebox-epg/release/epg.xml.gz
```

The same feed can be used by the Raspberry Pi 3B and other Kodi boxes with the matching IPTV channel IDs.
