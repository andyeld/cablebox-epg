#!/usr/bin/env python3
import json
import os
import runpy
import sqlite3
import sys
import time
import urllib.request


BUILDER_DIR = os.environ.get('EPG_BUILDER_DIR', '/storage/epg_generator')
os.environ['EPG_CACHE_DIR'] = '/storage/epg_cache'
os.environ['EPG_PLAYLIST'] = '/storage/IPTV_Playlist.m3u'
os.environ['EPG_OUTPUT'] = '/storage/epg.xml.gz'
sys.path.insert(0, BUILDER_DIR)

build_result = runpy.run_path(
    os.path.join(BUILDER_DIR, 'build_epg.py'),
    run_name='__main__',
)


def kodi_rpc(method, params=None):
    payload = json.dumps({
        'jsonrpc': '2.0',
        'id': 1,
        'method': method,
        'params': params or {},
    }).encode()
    request = urllib.request.Request(
        'http://127.0.0.1:8080/jsonrpc',
        data=payload,
        headers={'Content-Type': 'application/json'},
    )
    with urllib.request.urlopen(request, timeout=10) as response:
        result = json.load(response)
    if 'error' in result:
        raise RuntimeError(f'Kodi {method} failed: {result["error"]}')
    return result.get('result')


def clear_epg_scan_markers():
    database_dir = '/storage/.kodi/userdata/Database'
    for filename in os.listdir(database_dir):
        if not filename.startswith('Epg') or not filename.endswith('.db'):
            continue
        database_path = os.path.join(database_dir, filename)
        with sqlite3.connect(database_path, timeout=10) as connection:
            found = connection.execute(
                "SELECT 1 FROM sqlite_master WHERE type='table' AND name='lastepgscan'"
            ).fetchone()
            if found:
                connection.execute('DELETE FROM lastepgscan')


players = kodi_rpc('Player.GetActivePlayers')
if not isinstance(players, list):
    raise RuntimeError('Kodi returned an invalid active-player list')

if players:
    clear_epg_scan_markers()
    print('Playback is active; guide refresh markers cleared without interrupting playback.')
    notification_message = (
        f'EPG file updated with {len(build_result["programmes_xml"])} listings. '
        'Guide refresh will complete when playback stops.'
    )
else:
    kodi_rpc('Addons.SetAddonEnabled', {
        'addonid': 'pvr.iptvsimple',
        'enabled': False,
    })
    time.sleep(2)
    clear_epg_scan_markers()
    last_error = None
    for _ in range(30):
        try:
            kodi_rpc('Addons.SetAddonEnabled', {
                'addonid': 'pvr.iptvsimple',
                'enabled': True,
            })
            last_error = None
            break
        except (OSError, TimeoutError) as error:
            last_error = error
            time.sleep(2)
    if last_error:
        raise RuntimeError('Could not re-enable IPTV Simple after guide refresh') from last_error
    print('IPTV Simple reloaded from the freshly generated local guide.')
    notification_message = (
        f'EPG updated: {len(build_result["programmes_xml"])} listings are ready.'
    )

kodi_rpc('GUI.ShowNotification', {
    'title': 'EPG Updated',
    'message': notification_message,
    'displaytime': 8000,
})
print('Kodi displayed the EPG update notification.')
