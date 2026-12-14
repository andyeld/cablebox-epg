import os, gzip, re, time, urllib.request
from datetime import datetime, timezone
from xml.sax.saxutils import escape, quoteattr
from epg_time import (
    adjust_programme_times,
    generate_continuous_programmes,
    has_future_programme,
)
from xumo_epg import (
    REUTERS_GUIDE_ID,
    REUTERS_GUIDE_TITLE,
    fetch_reuters_programmes,
)

BASE_DIR  = os.path.dirname(os.path.abspath(__file__))
CACHE_DIR = os.environ.get('EPG_CACHE_DIR', os.path.join(BASE_DIR, 'cache'))
M3U_PATH  = os.environ.get(
    'EPG_PLAYLIST',
    os.path.join(BASE_DIR, 'IPTV_Playlist_master_248.m3u'),
)
OUT_GZ    = os.environ.get('EPG_OUTPUT', os.path.join(BASE_DIR, 'epg.xml.gz'))
CONTINUOUS_GUIDES = {
    'TampaBay28Plus.us': 'Tampa Bay 28+ News',
    '492874': 'CNA News and Current Affairs',
    'GB1300001RX': 'DW English News and Current Affairs',
    'GBBD1100002L5': 'France 24 News',
}

os.makedirs(CACHE_DIR, exist_ok=True)

SOURCES = [
    ('pluto_us.xml.gz',   'https://i.mjh.nz/PlutoTV/us.xml.gz'),
    ('pluto_ca.xml.gz',   'https://i.mjh.nz/PlutoTV/ca.xml.gz'),
    ('samsung_us.xml.gz', 'https://i.mjh.nz/SamsungTVPlus/us.xml.gz'),
    ('samsung_gb.xml.gz', 'https://i.mjh.nz/SamsungTVPlus/gb.xml.gz'),
    ('samsung_in.xml.gz', 'https://i.mjh.nz/SamsungTVPlus/in.xml.gz'),
    ('plex_us.xml.gz',    'https://i.mjh.nz/Plex/us.xml.gz'),
    ('plex_ca.xml.gz',    'https://i.mjh.nz/Plex/ca.xml.gz'),
    ('epgtalk.xml.gz',    'https://raw.githubusercontent.com/acidjesuz/EPGTalk/master/guide.xml.gz'),
    ('epg_us.xml.gz',     'https://epg.pw/xmltv/epg_US.xml.gz'),
    ('epg_za.xml.gz',     'https://epg.pw/xmltv/epg_ZA.xml.gz'),
    ('epg_roku.xml.gz',   'https://i.mjh.nz/Roku/all.xml.gz'),
]

print("=== 1. DOWNLOADING EPG SOURCES ===")
headers = {'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
for fname, url in SOURCES:
    dest = os.path.join(CACHE_DIR, fname)
    print(f"Downloading {fname} from {url}...")
    try:
        req = urllib.request.Request(url, headers=headers)
        with urllib.request.urlopen(req, timeout=60) as r, open(dest, 'wb') as f:
            f.write(r.read())
        size_kb = os.path.getsize(dest) // 1024
        print(f"   ✓ Saved {fname} ({size_kb} KB)")
    except Exception as e:
        print(f"   ✗ Error downloading {fname}: {e}")

print("\n=== 2. PARSING MASTER 248 PLAYLIST ===")
with open(M3U_PATH, 'r', encoding='utf-8', errors='ignore') as f:
    m3u_lines = f.readlines()

channels = []
for i, line in enumerate(m3u_lines):
    if line.startswith('#EXTINF:'):
        title = line.split(',')[-1].strip()
        clean_title = re.sub(r'[^\w\s]', '', title).strip().lower()
        m_tid = re.search(r'tvg-id="([^"]*)"', line)
        tid = m_tid.group(1).strip() if m_tid else ''
        m_cid = re.search(r'channel-id="([^"]*)"', line)
        cid = m_cid.group(1).strip() if m_cid else ''
        channels.append({
            'num': len(channels) + 1,
            'line_idx': i,
            'title': title,
            'clean_title': clean_title,
            'tvg_id': tid,
            'channel_id': cid
        })

print(f"Loaded {len(channels)} channels from master playlist.")

reuters_guide_ids = {
    ch['tvg_id']
    for ch in channels
    if ch['title'].strip().casefold() == REUTERS_GUIDE_TITLE.casefold()
    and ch['tvg_id']
}
if not reuters_guide_ids:
    reuters_guide_ids.add(REUTERS_GUIDE_ID)

print("\n=== 3. INDEXING XMLTV SOURCES ===")
channel_source_map = {}
name_to_channel_id = {}
channel_xml_map = {}

source_files = [os.path.join(CACHE_DIR, f) for f in os.listdir(CACHE_DIR) if f.endswith('.xml.gz')]
print(f"Reading {len(source_files)} source files...")

t0 = time.time()
for fpath in source_files:
    fname = os.path.basename(fpath)
    if os.path.getsize(fpath) == 0: continue
    try:
        with gzip.open(fpath, 'rt', encoding='utf-8', errors='ignore') as gz:
            content = gz.read()
        for m in re.finditer(r'(<channel\s+id="([^"]+)">.*?</channel>)', content, re.DOTALL):
            full_ch, cid = m.group(1), m.group(2)
            if cid not in channel_source_map:
                channel_source_map[cid] = fname
                channel_xml_map[cid] = full_ch
            for dn in re.findall(r'<display-name[^>]*>(.*?)</display-name>', full_ch):
                cdn = re.sub(r'[^\w\s]', '', dn).strip().lower()
                if cdn and cdn not in name_to_channel_id:
                    name_to_channel_id[cdn] = cid
    except Exception as e:
        print(f"   Error parsing {fname}: {e}")

print(f"Indexed {len(channel_source_map)} channel IDs in {time.time()-t0:.1f}s.")

print("\n=== 4. MATCHING PLAYLIST CHANNELS ===")
source_to_m3u = {}
matched_count = 0
unmatched = []

for ch in channels:
    if ch['title'].strip().casefold() == REUTERS_GUIDE_TITLE.casefold():
        unmatched.append(ch)
        continue

    chosen_id = None
    if ch['tvg_id'] and ch['tvg_id'] in channel_source_map:
        chosen_id = ch['tvg_id']
    elif ch['channel_id'] and ch['channel_id'] in channel_source_map:
        chosen_id = ch['channel_id']
    elif ch['clean_title'] in name_to_channel_id:
        chosen_id = name_to_channel_id[ch['clean_title']]

    if chosen_id:
        matched_count += 1
        m3u_key = ch['tvg_id'] if ch['tvg_id'] else (ch['channel_id'] if ch['channel_id'] else chosen_id)
        if chosen_id not in source_to_m3u:
            source_to_m3u[chosen_id] = []
        source_to_m3u[chosen_id].append((m3u_key, ch['title']))
    else:
        unmatched.append(ch)

print(f"Matched {matched_count} / {len(channels)} channels ({matched_count*100//len(channels)}%).")

print("\n=== 5. EXTRACTING PROGRAMMES ===")
programmes_xml = []
channels_xml = []

for src_id, m3u_list in source_to_m3u.items():
    for m3u_key, m3u_title in m3u_list:
        channels_xml.append(
            f'  <channel id={quoteattr(m3u_key)}>\n'
            f'    <display-name>{escape(m3u_title)}</display-name>\n'
            '  </channel>'
        )

for guide_id, guide_title in CONTINUOUS_GUIDES.items():
    if not any(f'id={quoteattr(guide_id)}' in channel_xml for channel_xml in channels_xml):
        channels_xml.append(
            f'  <channel id={quoteattr(guide_id)}>\n'
            f'    <display-name>{escape(guide_title)}</display-name>\n'
            '  </channel>'
        )

print("\nFetching Reuters Now schedule from Xumo...")
reuters_programmes = fetch_reuters_programmes()
for guide_id in reuters_guide_ids:
    channels_xml.append(
        f'  <channel id={quoteattr(guide_id)}>\n'
        f'    <display-name>{escape(REUTERS_GUIDE_TITLE)}</display-name>\n'
        '  </channel>'
    )
    programmes_xml.extend(
        programme.replace(
            f'channel={quoteattr(REUTERS_GUIDE_ID)}',
            f'channel={quoteattr(guide_id)}',
            1,
        )
        for programme in reuters_programmes
    )
print(f"Loaded {len(reuters_programmes)} Reuters Now listings.")

t0 = time.time()
prog_regex = re.compile(r'(<programme\s+[^>]*channel="([^"]+)"[^>]*>.*?</programme>)', re.DOTALL)
for fpath in source_files:
    fname = os.path.basename(fpath)
    if os.path.getsize(fpath) == 0: continue
    try:
        with gzip.open(fpath, 'rt', encoding='utf-8', errors='ignore') as gz:
            content = gz.read()
        for m in prog_regex.finditer(content):
            full_prog, src_cid = m.group(1), m.group(2)
            if src_cid in source_to_m3u:
                for m3u_key, _ in source_to_m3u[src_cid]:
                    if m3u_key == src_cid:
                        programme = full_prog
                    else:
                        programme = re.sub(
                            r'channel="[^"]+"',
                            f'channel={quoteattr(m3u_key)}',
                            full_prog,
                            count=1
                        )
                    programmes_xml.append(adjust_programme_times(programme, m3u_key))
    except Exception as e:
        print(f"   Error parsing {fname}: {e}")

print(f"Extracted {len(programmes_xml)} programme entries in {time.time()-t0:.1f}s.")

fallback_now = datetime.now(timezone.utc)
for guide_id, guide_title in CONTINUOUS_GUIDES.items():
    if not has_future_programme(programmes_xml, guide_id, fallback_now):
        fallback_programmes = generate_continuous_programmes(
            guide_id,
            guide_title,
            fallback_now,
        )
        programmes_xml.extend(fallback_programmes)
        print(f"Added continuous fallback listings for {guide_title}.")

print(f"\n=== 6. WRITING {OUT_GZ} ===")
with gzip.open(OUT_GZ, 'wt', encoding='utf-8') as out:
    out.write('<?xml version="1.0" encoding="utf-8" ?>\n')
    out.write('<!DOCTYPE tv SYSTEM "xmltv.dtd">\n')
    out.write('<tv generator-info-name="CableBox-EPG-Cloud">\n')
    for ch_xml in channels_xml:
        out.write(ch_xml + '\n')
    for prog in programmes_xml:
        out.write('  ' + prog + '\n')
    out.write('</tv>\n')

gz_kb = os.path.getsize(OUT_GZ) // 1024
print(f"✓ Created {OUT_GZ}: {len(programmes_xml)} programmes, {gz_kb} KB")
print("\nDone!")
