import os, re, json, shutil, socket, subprocess, sys, time
try:
    if hasattr(sys.stdout, 'reconfigure'): sys.stdout.reconfigure(encoding='utf-8', errors='replace')
    if hasattr(sys.stderr, 'reconfigure'): sys.stderr.reconfigure(encoding='utf-8', errors='replace')
except Exception:
    pass

# --- CELL 2 ---
# 🔑 Step 2: Configure API Keys, Category 2 Credentials & Output Paths
import shutil
import os, json
from pathlib import Path

GROQ_KEYS = [k.strip() for k in os.environ.get("GROQ_API_KEYS", "").split(",") if k.strip()]

# Category 2 Page Credentials (Replace placeholders once new Facebook Page is created)
FB_PAGE_ID = os.environ.get('CB_FB_PAGE_ID', '1487083841150326')
FB_PAGE_ACCESS_TOKEN = os.environ.get('CB_FB_PAGE_ACCESS_TOKEN', os.environ.get("FB_PAGE_ACCESS_TOKEN", ""))

# GitHub Master Sync Credentials
GITHUB_OWNER = '9329238475x-wq'
GITHUB_REPO = 'The-Underworld-Tapes-Automation'
GITHUB_BRANCH = 'main'
GITHUB_HISTORY_PATH = 'crazy_builds_pipeline/crazy_builds_posted_history.json'
GITHUB_TOKEN = os.environ.get('GITHUB_TOKEN', os.environ.get('GH_PAT', ''))

# Instant Gmail Alert
ALERT_GMAIL = os.environ.get('ALERT_GMAIL', '')
ALERT_GMAIL_PASS = os.environ.get('ALERT_GMAIL_PASS', '')

try:
    from kaggle_secrets import UserSecretsClient
    sec = UserSecretsClient()
    for s_key, target_var in [
        ('GROQ_API_KEYS', 'GROQ_KEYS'),
        ('CB_FB_PAGE_ID', 'FB_PAGE_ID'),
        ('CB_FB_PAGE_ACCESS_TOKEN', 'FB_PAGE_ACCESS_TOKEN'),
        ('GITHUB_TOKEN', 'GITHUB_TOKEN'),
        ('GH_PAT', 'GITHUB_TOKEN')
    ]:
        try:
            val = sec.get_secret(s_key)
            if val:
                if target_var == 'GROQ_KEYS':
                    GROQ_KEYS = [k.strip() for k in val.split(',') if k.strip()]
                elif target_var == 'FB_PAGE_ID':
                    FB_PAGE_ID = val.strip()
                elif target_var == 'FB_PAGE_ACCESS_TOKEN':
                    FB_PAGE_ACCESS_TOKEN = val.strip()
                elif target_var == 'GITHUB_TOKEN' and not GITHUB_TOKEN:
                    GITHUB_TOKEN = val.strip()
        except Exception:
            pass
except Exception:
    pass

# Detect environment (Kaggle vs Local)
if os.name != 'nt' and Path('/kaggle/working').exists() and not os.environ.get('GITHUB_ACTIONS'):
    WORK_DIR = Path('/kaggle/working/output')
    LOCAL_HISTORY_FILE = Path('/kaggle/working/crazy_builds_posted_history.json')
else:
    WORK_DIR = Path('output').resolve()
    LOCAL_HISTORY_FILE = Path('crazy_builds_posted_history.json').resolve()

WORK_DIR.mkdir(exist_ok=True, parents=True)

# Engine Parameters (14 to 18 Minutes Target + Dual Speed)
FRESH_HOURS_WINDOW = 12.0
MIN_RAW_DURATION_S = 780.0
TARGET_FINAL_MIN_S = 840.0    # 14 minutes
TARGET_FINAL_MAX_S = 1080.0   # 18 minutes
SPEECH_SPEED = 1.14           # Natural punchy dialogue pacing
MONTAGE_SPEED = 2.0           # Timelapse speed for silent mechanical montages
SILENT_GAP_MIN_S = 6.0        # Silence >= 6.0s speeds up to 2.0x

print(f'✓ Loaded {len(GROQ_KEYS)} Groq Keys | WORK_DIR: {WORK_DIR}')

# --- CELL 3 ---

_WARP_ROTATE_COUNT = 0
def rotate_warp_proxy(max_rotations=4):
    """Regenerates a fresh Cloudflare WARP WireProxy tunnel to escape YouTube bot-guard IP blocks."""
    global _WARP_ROTATE_COUNT
    if _WARP_ROTATE_COUNT >= max_rotations:
        return os.environ.get('WARP_SOCKS_PROXY', '').strip()
    _WARP_ROTATE_COUNT += 1
    try:
        import socket, tarfile, urllib.request
        _wd = Path('/tmp/warp_bin')
        _wd.mkdir(parents=True, exist_ok=True)
        _wg, _wp = _wd / 'wgcf', _wd / 'wireproxy'
        if not (_wg.exists() and _wp.exists()):
            return os.environ.get('WARP_SOCKS_PROXY', '').strip()
        old_ip = os.environ.get('WARP_LAST_IP', '')
        subprocess.run(['pkill', '-f', 'wireproxy'], check=False, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        time.sleep(1.0)
        for fn in ('wgcf-account.toml', 'wgcf-profile.conf', 'wp.conf'):
            try: (_wd / fn).unlink(missing_ok=True)
            except Exception: pass
        subprocess.run([str(_wg), 'register', '--accept-tos'], cwd=str(_wd), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        subprocess.run([str(_wg), 'generate'], cwd=str(_wd), check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        _wc = _wd / 'wp.conf'
        _wc.write_text((_wd / 'wgcf-profile.conf').read_text(encoding='utf-8') + '\n[Socks5]\nBindAddress = 127.0.0.1:1080\n', encoding='utf-8')
        subprocess.Popen([str(_wp), '-c', str(_wc)], cwd=str(_wd), stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(15):
            try:
                with socket.create_connection(('127.0.0.1', 1080), timeout=1):
                    break
            except OSError:
                time.sleep(0.5)
        r_ip = requests.get('https://api.ipify.org', proxies={'http': 'socks5h://127.0.0.1:1080', 'https': 'socks5h://127.0.0.1:1080'}, timeout=8)
        if r_ip.status_code == 200 and r_ip.text.strip():
            new_ip = r_ip.text.strip()
            os.environ['WARP_SOCKS_PROXY'] = 'socks5://127.0.0.1:1080'
            os.environ['WARP_LAST_IP'] = new_ip
            print(f'🔄 Rotated Cloudflare WARP IP (#{_WARP_ROTATE_COUNT}): {old_ip or "?"} -> {new_ip}')
            return os.environ['WARP_SOCKS_PROXY']
    except Exception as e:
        print(f'⚠️ WARP rotate note: {str(e)[:120]}')
    return os.environ.get('WARP_SOCKS_PROXY', '').strip()

# 🧠 Step 3: Core Engine (Channels, Zero-Repeat History Sync, AI Brain, Dual-Speed & 9:16 Compositor)
import os, sys, time, json, subprocess, requests, textwrap, re, random, base64
import xml.etree.ElementTree as ET
import concurrent.futures
from datetime import datetime, timezone, timedelta
from pathlib import Path

# 🔒 Verified YouTube Cookies for Datacenter Execution
COOKIES_DATA = ""
COOKIE_PATH = WORK_DIR / 'cookies.txt'
YT_COOKIES_B64 = "__YT_COOKIES_B64__"
_env_cookies = os.environ.get('YT_COOKIES_TXT', '').strip()
if _env_cookies:
    with open(COOKIE_PATH, 'w', encoding='utf-8') as f:
        f.write(_env_cookies + '\n')
    print(f"🔒 Loaded env YouTube cookies at: {COOKIE_PATH}")
elif YT_COOKIES_B64 and not YT_COOKIES_B64.startswith("__"):
    import base64 as _b64
    with open(COOKIE_PATH, 'w', encoding='utf-8') as f:
        f.write(_b64.b64decode(YT_COOKIES_B64).decode('utf-8').strip() + '\n')
    print(f"🔒 Loaded injected YT_COOKIES_TXT secret at: {COOKIE_PATH}")
else:
    with open(COOKIE_PATH, 'w', encoding='utf-8') as f:
        f.write(COOKIES_DATA.strip() + '\n')

CHANNEL_FEED_IDS = {
    'https://www.youtube.com/@propdepartment': 'UCU0wOR4RQA9L7ZBOeyQI20A',
    'https://www.youtube.com/@colinfurze': 'UCp68_FLety0O-n9QU6phsgw',
    'https://www.youtube.com/@Hacksmith': 'UCjgpFI5dU-D1-kh9H1muoxQ',
    'https://www.youtube.com/@GrindHardPlumbingCo': 'UCivi_f1nniBzEOfKhRoN12Q',
    'https://www.youtube.com/@whistlindiesel': 'UCdqp0KK_Io7TwK5cJMBvB0Q',
    'https://www.youtube.com/@WestenChamplin': 'UChRlaISXbl2gECFAmDzxgzg',
    'https://www.youtube.com/@integza': 'UC2avWDLN1EI3r1RZ_dlSxCw',
    'https://www.youtube.com/@bpsspace': 'UCILl8ozWuxnFYXIe2svjHhg',
    'https://www.youtube.com/@BoostedBoiz': 'UC8LsMvKJ-l8a8nASFsuH4Ww',
    'https://www.youtube.com/@RichRebuilds': 'UCfV0_wbjG8KJADuZT2ct4SA',
    'https://www.youtube.com/@BikesandBeards': 'UCEbCRO739v3_RDmv6_aw1QQ',
    'https://www.youtube.com/@CleetusM': 'UCh8f8vssLddD2PbnU3Ag_Bw',
    'https://www.youtube.com/@Donut': 'UCL6JmiMXKoXS6bpP1D3bk8g',
    'https://www.youtube.com/@goonzquad': 'UCwO_xoYm2vjhu4kZSxFO5mA',
    'https://www.youtube.com/@debossgarage': 'UCLXV9vzJwgYOyGaZlD89VfA',
}
TARGET_CHANNELS = [f"{url}/videos" for url in CHANNEL_FEED_IDS]


def extract_yt_id(v_url):
    m = re.search(r'(?:v=|\/shorts\/|youtu\.be\/|\/v\/|\/embed\/)([A-Za-z0-9_-]{11})', v_url or '')
    return m.group(1) if m else ''


def load_master_posted_history(page_id, page_token):
    """Combines GitHub master JSON ledger + local JSON + live Facebook Graph API video records."""
    print('🔍 Loading Zero-Repeat Master History (GitHub + Facebook Graph API)...')
    posted_keys = set()
    records = []

    raw_url = f"https://raw.githubusercontent.com/{GITHUB_OWNER}/{GITHUB_REPO}/{GITHUB_BRANCH}/{GITHUB_HISTORY_PATH}"
    try:
        r = requests.get(raw_url, timeout=12)
        if r.status_code == 200 and r.text.strip():
            gh_data = r.json()
            if isinstance(gh_data, list):
                records = gh_data
                print(f"✓ Synced {len(records)} historical entries from GitHub ledger.")
    except Exception as e:
        print(f"⚠️ GitHub history fetch note: {e}")

    if LOCAL_HISTORY_FILE.exists():
        try:
            loc_data = json.loads(LOCAL_HISTORY_FILE.read_text(encoding='utf-8'))
            existing_ids = {x.get('youtube_id') for x in records if isinstance(x, dict)}
            for item in loc_data:
                if isinstance(item, dict) and item.get('youtube_id') not in existing_ids:
                    records.append(item)
        except Exception:
            pass

    for item in records:
        if isinstance(item, dict):
            yid = (item.get('youtube_id') or '').strip().lower()
            t = (item.get('title') or '').strip().lower()
            if yid: posted_keys.add(yid)
            if t: posted_keys.add(t)

    if page_id and page_token and not str(page_id).startswith('YOUR_'):
        try:
            data = []
            next_url = f"https://graph.facebook.com/v20.0/{page_id}/videos?fields=id,title,description&limit=100&access_token={page_token}"
            for _ in range(10):
                if not next_url:
                    break
                r = requests.get(next_url, timeout=20)
                if r.status_code != 200:
                    break
                payload = r.json()
                batch = payload.get('data', [])
                if not batch:
                    break
                data.extend(batch)
                next_url = (payload.get('paging') or {}).get('next')
            for item in data:
                t = item.get('title', '').strip().lower()
                d = item.get('description', '').strip().lower()
                if t: posted_keys.add(t)
                if d:
                    posted_keys.add(d)
                    for ytid in re.findall(r'(?:v=|youtu\.be/|shorts/)([a-zA-Z0-9_-]{11})', d):
                        posted_keys.add(ytid.lower())
            sch_data = []
            sch_next = f"https://graph.facebook.com/v20.0/{page_id}/scheduled_posts?fields=id,message&limit=100&access_token={page_token}"
            for _ in range(5):
                if not sch_next:
                    break
                sch_r = requests.get(sch_next, timeout=20)
                if sch_r.status_code != 200:
                    break
                sch_payload = sch_r.json()
                sch_batch = sch_payload.get('data', [])
                if not sch_batch:
                    break
                sch_data.extend(sch_batch)
                sch_next = (sch_payload.get('paging') or {}).get('next')
            for sv in sch_data:
                msg = (sv.get('message') or '').strip().lower()
                if msg:
                    posted_keys.add(msg.splitlines()[0])
                    posted_keys.add(msg)
                    for ytid in re.findall(r'(?:v=|youtu\.be/|shorts/)([a-zA-Z0-9_-]{11})', msg):
                        posted_keys.add(ytid.lower())
            print(f"✓ Cross-checked {len(data)} live + {len(sch_data)} scheduled Facebook videos (full pagination).")
        except Exception as e:
            print(f"⚠️ Facebook history query note: {e}")

    print(f"🛡️ Duplicate Guard active with {len(posted_keys)} filter keys.")
    return posted_keys, records


def is_video_already_posted(v_url, v_title, posted_keys):
    if not posted_keys:
        return False
    vid_id = extract_yt_id(v_url).lower()
    if vid_id and vid_id in posted_keys:
        return True
    vt_clean = re.sub(r'[^a-z0-9 ]', '', (v_title or '').lower()).strip()
    if not vt_clean or len(vt_clean) <= 8:
        return False
    for entry in posted_keys:
        entry_clean = re.sub(r'[^a-z0-9 ]', '', entry).strip()
        if entry_clean and len(entry_clean) > 8 and (vt_clean in entry_clean or entry_clean in vt_clean):
            return True
    return False


def sync_posted_id_to_github(new_record, current_records):
    """Persists posted video ID to local ledger and pushes commit to GitHub."""
    existing_ids = {x.get('youtube_id') for x in current_records if isinstance(x, dict)}
    if new_record.get('youtube_id') not in existing_ids:
        current_records.append(new_record)

    updated_json = json.dumps(current_records, indent=2, ensure_ascii=False) + '\n'
    try:
        LOCAL_HISTORY_FILE.write_text(updated_json, encoding='utf-8')
        print(f"💾 Updated local ledger: {LOCAL_HISTORY_FILE}")
    except Exception as e:
        print(f"⚠️ Local save note: {e}")

    if GITHUB_TOKEN:
        api_url = f"https://api.github.com/repos/{GITHUB_OWNER}/{GITHUB_REPO}/contents/{GITHUB_HISTORY_PATH}"
        headers = {'Authorization': f'Bearer {GITHUB_TOKEN}', 'Accept': 'application/vnd.github+json'}
        try:
            r_get = requests.get(f"{api_url}?ref={GITHUB_BRANCH}", headers=headers, timeout=15)
            sha = None
            merged = list(current_records)
            if r_get.status_code == 200:
                meta = r_get.json()
                sha = meta.get('sha')
                try:
                    remote_list = json.loads(base64.b64decode(meta['content']).decode('utf-8'))
                    if isinstance(remote_list, list):
                        r_ids = {x.get('youtube_id') for x in remote_list if isinstance(x, dict)}
                        for item in merged:
                            if item.get('youtube_id') not in r_ids:
                                remote_list.append(item)
                        merged = remote_list
                except Exception:
                    pass

            b64_content = base64.b64encode((json.dumps(merged, indent=2, ensure_ascii=False) + '\n').encode('utf-8')).decode('utf-8')
            payload = {
                'message': f"chore(crazy-builds): record posted video {new_record['youtube_id']}",
                'content': b64_content,
                'branch': GITHUB_BRANCH
            }
            if sha:
                payload['sha'] = sha
            r_put = requests.put(api_url, headers=headers, json=payload, timeout=20)
            if r_put.status_code in (200, 201):
                print(f"☁️ Synced {new_record['youtube_id']} to GitHub master repository!")
                return True
            print(f"⚠️ GitHub API sync status {r_put.status_code}: {r_put.text[:180]}")
        except Exception as e:
            print(f"⚠️ GitHub API sync note: {e}")

    try:
        if subprocess.run(['git', 'rev-parse', '--is-inside-work-tree'], capture_output=True).returncode == 0:
            subprocess.run(['git', 'add', GITHUB_HISTORY_PATH], check=True)
            subprocess.run(['git', 'commit', '-m', f"chore(crazy-builds): record posted video {new_record['youtube_id']}"], capture_output=True)
            subprocess.run(['git', 'push', 'origin', GITHUB_BRANCH], capture_output=True, timeout=20)
            print(f"☁️ Pushed {new_record['youtube_id']} via local Git CLI!")
            return True
    except Exception:
        pass
    return False


def rank_candidates_2tier(unposted_pool, fresh_hours=12.0):
    """
    Pure 2-Tier Selection Engine:
      - Tier 1: Unposted uploads within <= fresh_hours (sorted strictly newest first).
      - Tier 2: Color-Trading Random Viral Game among Top 10 highest-viewed unposted videos across distinct channels.
    """
    fresh_pool = [v for v in unposted_pool if v['hours_ago'] <= fresh_hours]
    fresh_pool.sort(key=lambda x: x['hours_ago'])

    fresh_urls = {v['url'] for v in fresh_pool}
    evergreen_pool = [v for v in unposted_pool if v['url'] not in fresh_urls]
    evergreen_pool.sort(key=lambda x: x['views'], reverse=True)

    seen_ch = set()
    top_channel_picks = []
    for v in evergreen_pool:
        if v['channel'] not in seen_ch:
            top_channel_picks.append(v)
            seen_ch.add(v['channel'])
        if len(top_channel_picks) >= 10:
            break
    if len(top_channel_picks) < 10:
        for v in evergreen_pool:
            if v not in top_channel_picks:
                top_channel_picks.append(v)
            if len(top_channel_picks) >= 10:
                break

    random_top = list(top_channel_picks)
    random.shuffle(random_top)
    remaining_backups = [v for v in evergreen_pool if v not in random_top]
    return fresh_pool, random_top, fresh_pool + random_top + remaining_backups



def probe_youtube_meta(video_url, cookie_path=None):
    """Multi-backend probe returning {'duration': float, 'availability': str, 'is_live': bool} or None."""
    fresh_ci = bool(os.environ.get('YT_COOKIES_TXT', '').strip()) and os.environ.get('LOCAL_PC_MODE') != '1'
    cookie_cmd = ['yt-dlp', *_yt_js_args(), '--no-playlist', '--dump-json', '--no-download', '--no-warnings', '--ignore-no-formats-error', '--remote-components', 'ejs:github', '--cookies', str(cookie_path), video_url] if (cookie_path and Path(cookie_path).exists()) else None
    clean_cmd = ['yt-dlp', *_yt_js_args(), '--no-playlist', '--dump-json', '--no-download', '--no-warnings', '--ignore-no-formats-error', video_url]
    tsuite_cmd = ['yt-dlp', *_yt_js_args(), '--no-playlist', '--dump-json', '--no-download', '--no-warnings', '--ignore-no-formats-error', '--extractor-args', 'youtube:player_client=android_testsuite,ios,android', video_url]

    def _run_yt_probe(cmd, timeout_s=18):
        try:
            p = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
            if p.returncode == 0 and p.stdout.strip():
                meta = json.loads(p.stdout.strip().splitlines()[-1])
                dur = float(meta.get('duration') or 0.0)
                if dur > 0:
                    return {
                        'duration': dur,
                        'availability': meta.get('availability', 'public'),
                        'is_live': bool(meta.get('is_live') or meta.get('live_status') in ('is_live', 'is_upcoming'))
                    }
        except Exception:
            pass
        return None

    def _run_pytubefix_probe():
        try:
            from pytubefix import YouTube
            for cl in ('ANDROID_VR', 'IOS'):
                try:
                    yt = YouTube(video_url, client=cl, use_po_token=(cl in ('WEB', 'MWEB')))
                    vd = (yt.vid_info or {}).get('videoDetails', {})
                    ps = (yt.vid_info or {}).get('playabilityStatus', {})
                    if ps.get('status') in ('LOGIN_REQUIRED', 'UNPLAYABLE', 'ERROR'):
                        continue
                    dur = float(yt.length or 0.0)
                    if dur > 0:
                        return {'duration': dur, 'availability': 'public', 'is_live': bool(vd.get('isLive'))}
                except Exception:
                    continue
        except Exception:
            pass
        return None

    # On GitHub Actions with fresh Secret cookies, try fresh cookies FIRST; on Kaggle, try cookie-free first!
    if fresh_ci and cookie_cmd:
        res = _run_yt_probe(cookie_cmd, 20)
        if res: return res

    res = _run_yt_probe(clean_cmd, 15)
    if res: return res

    res = _run_pytubefix_probe()
    if res: return res

    _warp_px = os.environ.get('WARP_SOCKS_PROXY', '').strip()
    if _warp_px:  # warp_probe_added
        res = _run_yt_probe(['yt-dlp', *_yt_js_args(), '--proxy', _warp_px, '--no-playlist', '--dump-json', '--no-download', '--no-warnings', '--ignore-no-formats-error', video_url], 20)
        if res: return res
    res = _run_yt_probe(tsuite_cmd, 18)
    if res: return res

    if not fresh_ci and cookie_cmd:
        res = _run_yt_probe(cookie_cmd, 18)
        if res: return res
    return None


def _yt_js_args():
    import shutil
    if shutil.which('deno'): return ['--js-runtimes', 'deno']
    if shutil.which('node'): return ['--js-runtimes', 'node']
    if shutil.which('nodejs'): return ['--js-runtimes', 'nodejs']
    return []

def download_hd_via_cascade(video_url, out_full_path, cookie_path=None, min_bytes=400000):
    """Downloads best <=1080p MP4 using fresh Secret cookies (CI) or clean cookie-free Kaggle + pytubefix + fallbacks."""
    out_p = Path(out_full_path)
    fresh_ci = bool(os.environ.get('YT_COOKIES_TXT', '').strip()) and os.environ.get('LOCAL_PC_MODE') != '1'
    has_cookie = bool(cookie_path and Path(cookie_path).exists())

    def _valid(p=out_p):
        return p.exists() and p.stat().st_size >= min_bytes

    def _run_yt_dl(label, extra_args):
        try:
            cmd = [
                'yt-dlp', '--no-playlist', '--no-warnings', '--newline', '--progress',
                '--continue', '--part', '--retries', '20', '--fragment-retries', '20',
                '--concurrent-fragments', '2', '--http-chunk-size', '10M', '--socket-timeout', '30',
                *_yt_js_args(), *extra_args,
                '-f', 'bv*[vcodec^=avc1][height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080][ext=mp4]+ba[ext=m4a]/bv*[height<=1080]+ba/b[height<=1080]/b/best',
                '--write-info-json', '--no-clean-info-json', '--merge-output-format', 'mp4', '-o', str(out_p), video_url
            ]
            p = subprocess.Popen(
                cmd, stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                text=True, encoding='utf-8', errors='replace', bufsize=1
            )
            last_p_t = 0.0
            last_line = ''
            t_start = time.time()
            assert p.stdout is not None
            for raw_ln in p.stdout:
                ln = raw_ln.strip()
                if not ln:
                    continue
                if ln.startswith('[download]') and '%' in ln:
                    now_t = time.time()
                    if '100%' in ln or (now_t - last_p_t) >= 1.5:
                        last_p_t = now_t
                        print(ln, flush=True)
                elif 'ERROR:' in ln or 'Got error:' in ln or 'Merging formats' in ln or 'Destination:' in ln:
                    last_line = ln
                    if 'Merging formats' in ln or 'ERROR:' in ln:
                        print(f'ℹ️ yt-dlp[{label}] {ln[:160]}', flush=True)
                if (time.time() - last_p_t) > 240 and last_p_t > 0:
                    p.kill()
                    raise subprocess.TimeoutExpired(cmd, 240)
                if (time.time() - t_start) > 3600:
                    p.kill()
                    raise subprocess.TimeoutExpired(cmd, 3600)
            p.wait(timeout=30)
            if _valid():
                print(f"✓ Downloaded HD source via yt-dlp[{label}] ({out_p.stat().st_size/(1024*1024):.1f} MB)", flush=True)
                return str(out_p)
            if last_line:
                print(f"⚠️ yt-dlp[{label}] note: {last_line[:140]}", flush=True)
        except Exception as e:
            print(f"⚠️ yt-dlp[{label}] exc: {str(e)[:120]}", flush=True)
        return None

    def _run_pytubefix_dl():
        try:
            from pytubefix import YouTube
            v_tmp = out_p.parent / f"_ptv_{int(time.time())}.mp4"
            a_tmp = out_p.parent / f"_pta_{int(time.time())}.m4a"
            for cl in ('ANDROID_VR', 'IOS', 'MWEB', 'WEB', 'ANDROID_CREATOR', 'ANDROID'):
                try:
                    for p in (v_tmp, a_tmp, out_p):
                        if p.exists(): p.unlink()
                    yt = YouTube(video_url, client=cl, use_po_token=(cl in ('WEB', 'MWEB')))
                    v_stream = (
                        yt.streams.filter(adaptive=True, file_extension='mp4', res='1080p').first()
                        or yt.streams.filter(adaptive=True, file_extension='mp4', res='720p').first()
                        or yt.streams.filter(adaptive=True, file_extension='mp4', res='480p').first()
                        or yt.streams.filter(progressive=True, file_extension='mp4').order_by('resolution').desc().first()
                    )
                    if not v_stream:
                        continue
                    if v_stream.is_progressive:
                        v_stream.download(output_path=str(out_p.parent), filename=out_p.name)
                    else:
                        a_stream = (
                            yt.streams.filter(only_audio=True, mime_type='audio/mp4').order_by('abr').desc().first()
                            or yt.streams.filter(only_audio=True).order_by('abr').desc().first()
                        )
                        if not a_stream:
                            continue
                        v_stream.download(output_path=str(out_p.parent), filename=v_tmp.name)
                        a_stream.download(output_path=str(out_p.parent), filename=a_tmp.name)
                        subprocess.run(
                            ['ffmpeg', '-y', '-i', str(v_tmp), '-i', str(a_tmp), '-c:v', 'copy', '-c:a', 'aac', str(out_p)],
                            check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL
                        )
                    if _valid():
                        print(f"✓ Downloaded HD source via pytubefix[{cl}] ({out_p.stat().st_size/(1024*1024):.1f} MB)")
                        return str(out_p)
                except Exception as e:
                    print(f"⚠️ pytubefix[{cl}] note: {str(e)[:120]}")
                finally:
                    for p in (v_tmp, a_tmp):
                        if p.exists():
                            try: p.unlink()
                            except Exception: pass
        except Exception as e:
            print(f"⚠️ pytubefix init note: {e}")
        return None

    # Order attempts dynamically: Fresh Secret cookies first on GitHub Actions; clean cookie-free first on Kaggle!
    if fresh_ci and has_cookie:
        res = _run_yt_dl('secret-cookies+ejs', ['--cookies', str(cookie_path), '--remote-components', 'ejs:github'])
        if res: return res
        res = _run_yt_dl('secret-cookies+mweb', ['--cookies', str(cookie_path), '--remote-components', 'ejs:github', '--extractor-args', 'youtube:player_client=mweb,web'])
        if res: return res

    res = _run_yt_dl('clean', [])
    if res: return res

    _warp_px = os.environ.get('WARP_SOCKS_PROXY', '').strip()
    if _warp_px:
        if has_cookie:
            res = _run_yt_dl('warp+cookies', ['--proxy', _warp_px, '--cookies', str(cookie_path), '--remote-components', 'ejs:github'])
            if res: return res
        res = _run_yt_dl('warp+clean', ['--proxy', _warp_px])
        if res: return res
    # 2026 Hard Anti-Bot Strategy: BotGuard PO-Token + modern fallback clients
    res = _run_yt_dl('pot+mweb_tv_embed', [
        '--extractor-args', 'youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416',
        '--extractor-args', 'youtube:player_client=mweb,tv_downgraded,web_embedded',
    ])
    if res: return res
    if _warp_px:
        res = _run_yt_dl('warp+pot+mweb_tv', [
            '--proxy', _warp_px,
            '--extractor-args', 'youtubepot-bgutilhttp:base_url=http://127.0.0.1:4416',
            '--extractor-args', 'youtube:player_client=mweb,tv_downgraded,web_embedded',
        ])
        if res: return res
    res = _run_pytubefix_dl()
    if res: return res

    res = _run_yt_dl('android_testsuite', ['--extractor-args', 'youtube:player_client=android_testsuite'])
    if res: return res
    _rot_px = rotate_warp_proxy()
    if _rot_px:
        res = _run_yt_dl('warp_rotated+clean', ['--proxy', _rot_px])
        if res: return res
        if has_cookie:
            res = _run_yt_dl('warp_rotated+cookies', ['--proxy', _rot_px, '--cookies', str(cookie_path), '--remote-components', 'ejs:github'])
            if res: return res

    if not fresh_ci and has_cookie:
        res = _run_yt_dl('cookies', ['--cookies', str(cookie_path), '--remote-components', 'ejs:github'])
        if res: return res
        res = _run_yt_dl('cookies+safari', ['--cookies', str(cookie_path), '--remote-components', 'ejs:github', '--extractor-args', 'youtube:player_client=web_safari,web'])
        if res: return res

    return None

def get_candidate_videos(target_channels, posted_keys, fresh_hours=12.0, min_raw_dur=780.0, probe_ytdlp=True):
    print(f'📡 Scanning {len(target_channels)} Crazy Builds RSS feeds (Fresh window: <={fresh_hours}h)...')
    now_utc = datetime.now(timezone.utc)

    def fetch_channel_feed(ch_url):
        clean = ch_url.replace('/videos', '')
        cid = CHANNEL_FEED_IDS.get(clean)
        if not cid:
            return []
        feed_url = f'https://www.youtube.com/feeds/videos.xml?channel_id={cid}'
        videos = []
        rss_ok = False
        for attempt in range(3):
            try:
                rf = requests.get(feed_url, headers={'User-Agent': 'Mozilla/5.0'}, timeout=10)
                if rf.status_code == 200 and rf.content.strip().startswith(b'<'):
                    root = ET.fromstring(rf.content)
                    ns = {
                        'atom': 'http://www.w3.org/2005/Atom',
                        'yt': 'http://www.youtube.com/xml/schemas/2015',
                        'media': 'http://search.yahoo.com/mrss/'
                    }
                    for e in root.findall('atom:entry', ns)[:15]:
                        t_el = e.find('atom:title', ns)
                        v_el = e.find('yt:videoId', ns)
                        p_el = e.find('atom:published', ns)
                        if t_el is None or v_el is None or p_el is None:
                            continue
                        t = (t_el.text or '').strip()
                        vid = (v_el.text or '').strip()
                        pub = (p_el.text or '').strip()
                        if '#short' in t.lower():
                            continue
                        dt = datetime.fromisoformat(pub)
                        diff_h = (now_utc - dt).total_seconds() / 3600.0
                        views = 0
                        stat = e.find('.//media:statistics', ns)
                        if stat is not None:
                            try: views = int(stat.attrib.get('views', 0))
                            except Exception: pass
                        v_url = f'https://www.youtube.com/watch?v={vid}'
                        if is_video_already_posted(v_url, t, posted_keys):
                            continue
                        videos.append({
                            'url': v_url,
                            'video_id': vid,
                            'title': t,
                            'published': pub,
                            'hours_ago': diff_h,
                            'views': views,
                            'channel': clean
                        })
                    rss_ok = True
                    break
            except Exception:
                pass
            time.sleep(0.7 * (attempt + 1))
        if not rss_ok:
            try:
                p = subprocess.run(['yt-dlp', '--flat-playlist', '--playlist-items', '1-10', '--dump-json', '--no-warnings', f'{clean}/videos'], capture_output=True, text=True, timeout=22)
                for line in p.stdout.splitlines():
                    try:
                        d = json.loads(line)
                        vid = (d.get('id') or '').strip()
                        t = (d.get('title') or '').strip()
                        if not vid or not t or '#short' in t.lower():
                            continue
                        v_url = f'https://www.youtube.com/watch?v={vid}'
                        if is_video_already_posted(v_url, t, posted_keys):
                            continue
                        videos.append({'url': v_url, 'video_id': vid, 'title': t, 'duration': float(d.get('duration') or 0.0), 'published': '', 'hours_ago': 48.0, 'views': int(d.get('view_count') or 0), 'channel': clean})
                    except Exception:
                        pass
            except Exception:
                pass
        return videos

    with concurrent.futures.ThreadPoolExecutor(max_workers=5) as ex:
        results = list(ex.map(fetch_channel_feed, target_channels))

    unposted_pool = [v for sub in results for v in sub]
    print(f"📊 Collected {len(unposted_pool)} fresh/evergreen UNPOSTED videos across 30 channels.")

    fresh_pool, random_top, ordered_queue = rank_candidates_2tier(unposted_pool, fresh_hours=fresh_hours)

    if fresh_pool:
        print(f"🔥 TIER 1 ACTIVE ({len(fresh_pool)} video(s) <= {fresh_hours}h): Picking latest first!")
        for v in fresh_pool[:5]:
            print(f"  • [{v['hours_ago']:.1f}h ago | {v['views']:,} views] {v['title'][:55]} ({v['channel'].split('/')[-1]})")
    else:
        print(f"🎲 TIER 2 ACTIVE (0 videos <= {fresh_hours}h): Color-Trading Random Viral Picker on Top {len(random_top)}!")
        for v in random_top[:5]:
            print(f"  • [{v['views']:,} views | {v['hours_ago']/24:.1f}d ago] {v['title'][:55]} ({v['channel'].split('/')[-1]})")

    # Zero-spam 2026 Anti-Bot Mode: NEVER probe 40 watch pages before download!
    queued_candidates = []
    for item in ordered_queue:
        dur_f = float(item.get('duration') or 0.0)
        if dur_f > 0 and dur_f < min_raw_dur:
            continue
        item['duration'] = dur_f
        item['tier'] = 'tier1_fresh' if item['hours_ago'] <= fresh_hours else 'tier2_random_viral'
        queued_candidates.append(item)
        if len(queued_candidates) >= 20:
            break
    print(f"⚡ Zero-spam candidate queue ready: {len(queued_candidates)} builds videos (duration checked after single-shot download).")
    return queued_candidates


class CrazyBuildsBrain:
    """Groq AI Brain tuned specifically for 14-18m Crazy Builds / Mad Science arcs."""
    def __init__(self, keys, models=('llama-3.3-70b-versatile', 'llama-3.1-8b-instant', 'mixtral-8x7b-32768')):
        self.keys = keys
        self.models = list(models)
        self.key_idx = 0

    def _get_key(self):
        k = self.keys[self.key_idx]
        self.key_idx = (self.key_idx + 1) % len(self.keys)
        return k

    def call_json(self, sys_p, user_p, temperature=0.5):
        for model in self.models:
            for _ in range(len(self.keys)):
                key = self._get_key()
                headers = {'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'}
                payload = {
                    'model': model,
                    'messages': [
                        {'role': 'system', 'content': sys_p + '\nOUTPUT ONLY RAW VALID JSON.'},
                        {'role': 'user', 'content': user_p}
                    ],
                    'temperature': temperature,
                    'response_format': {'type': 'json_object'}
                }
                try:
                    r = requests.post('https://api.groq.com/openai/v1/chat/completions', headers=headers, json=payload, timeout=25)
                    if r.status_code in (429, 401, 413):
                        time.sleep(0.5); continue
                    r.raise_for_status()
                    c = r.json()['choices'][0]['message']['content'].strip()
                    if c.startswith('```'):
                        c = '\n'.join([l for l in c.splitlines() if not l.startswith('```')]).strip()
                    return json.loads(c)
                except Exception:
                    time.sleep(0.4)
        return {}

    def select_best_clip(self, condensed_transcript, v_dur=None, min_raw=960.0, max_raw=1260.0):
        sys_p = """You are an elite viral engineering documentary editor cutting 14-18 minute Crazy Builds / Mad Science episodes for Facebook Watch.
Analyze the transcript and perform two missions:

MISSION 1 - GENUINE OPENING HOOK (0s to 60s ONLY):
- A genuine hook is a jaw-dropping build failure, test fire, explosion preview, or insane engineering claim shown before the sponsor/intro.
- STRICTLY REJECT: channel welcomes ("Hi guys welcome back"), sponsor reads, merch plugs.
- If no genuine explosive teaser exists in 0-60s, set: 'has_hook': false, 'hook_start': null, 'hook_end': null.

MISSION 2 - FULL BUILD + CLIMAX TEST ARC (16 to 21 minutes raw cut):
- Skip opening sponsor reads and slow intros.
- Pick 'story_start' where the crazy build/challenge kicks off and stretch 'story_end' so viewers experience BOTH the insane engineering build AND the dramatic final test/climax.
- Target raw clip duration between 960s (16m) and 1260s (21m), since speech speedup (1.14x) + 2x montage will shape it into a clean 14-18 minute final video.

Return JSON: {"has_hook": bool, "hook_start": float or null, "hook_end": float or null, "story_start": float, "story_end": float, "story_reason": str}"""
        res = self.call_json(sys_p, "Transcript:\n" + condensed_transcript[:7500], temperature=0.25)

        has_hook = False
        hook_st, hook_et, hook_dur = 0.0, 0.0, 0.0
        if res.get('has_hook') and res.get('hook_start') is not None and res.get('hook_end') is not None:
            try:
                hs = max(0.0, float(res['hook_start']))
                he = float(res['hook_end'])
                if 4.0 <= (he - hs) <= 22.0 and he <= 75.0:
                    has_hook, hook_st, hook_et, hook_dur = True, hs, he, he - hs
            except Exception:
                pass

        st = float(res.get('story_start') or 45.0)
        if st < 20.0:
            st = 45.0

        target_raw = 1120.0
        if v_dur and v_dur > 0:
            available = max(0.0, v_dur - st - 5.0)
            if available < min_raw:
                st = max(15.0, v_dur - max_raw - 5.0)
                available = max(0.0, v_dur - st - 5.0)
            story_dur = min(max_raw, available)
            et = st + story_dur
        else:
            et = float(res.get('story_end') or (st + target_raw))
            story_dur = max(min_raw, min(max_raw, et - st))
            et = st + story_dur

        return {
            'has_hook': has_hook,
            'hook_start': round(hook_st, 2) if has_hook else None,
            'hook_end': round(hook_et, 2) if has_hook else None,
            'hook_duration': round(hook_dur, 2) if has_hook else 0.0,
            'story_start': round(st, 2),
            'story_end': round(et, 2),
            'story_duration': round(story_dur, 2),
            'story_reason': res.get('story_reason', '')
        }

    def generate_shocking_hook(self, clip_words_text, fallback_title=''):
        sys_p = """You are a viral Facebook Watch headline writer for Crazy Builds, Mad Science & Extreme Inventions.
Write ONE scroll-stopping top banner headline (10-16 words).
- Put 1-2 intense engineering/action words in ALL CAPS (e.g. INSANE, 4,000HP, DESTROYED, IMPOSSIBLE).
- Use 1-2 safe emojis ONLY from: ⚡ 🔥 😱 ⚠️ 💣
- Focus strictly on the insane machine/invention being built and tested.
Return JSON: {"shocking_hook": "..."}"""
        res = self.call_json(sys_p, f"Title: {fallback_title}\nTranscript:\n{clip_words_text[:3000]}", temperature=0.8)
        raw = (res.get('shocking_hook') or '').strip()
        return sanitize_hook_emojis(raw, fallback_title)

    def generate_fb_seo(self, clip_words_text, video_title, video_url, shocking_hook):
        sys_p = """You are a #1 Facebook Watch viral strategist for Engineering, Crazy Builds, and Mad Science videos.
Craft high-CPM metadata that sparks debate and comments:
1. TITLE: 70-85 chars, gripping curiosity, 1 safe emoji (⚡, 🔥, 😱, ⚠️).
2. DESCRIPTION: 3 punchy lines + 1 debate question (e.g., 'Would you dare drive this? Drop your thoughts below!').
3. HASHTAGS: 8-10 hashtags (#CrazyBuilds #MadScience #Engineering #Inventions #DIYBuilds #FBWatch #ViralVideos plus build-specific tags).
Return clean JSON: {"title": "...", "description": "...", "hashtags": "..."}"""
        parsed = self.call_json(sys_p, f"Title: {video_title}\nTranscript:\n{clip_words_text[:4500]}", temperature=0.7)
        fb_title = (parsed.get('title') or shocking_hook.split('\n')[0]).strip().replace('"', '')[:85]
        body = (parsed.get('description') or shocking_hook).strip()
        tags = parsed.get('hashtags') or '#CrazyBuilds #MadScience #Engineering #Inventions #FBWatch #Viral'
        if isinstance(tags, list):
            tags = ' '.join(tags)
        fb_desc = f"{body}\n\nOriginal Build: {video_title}\n\n{tags}".strip()
        return fb_title, fb_desc


def sanitize_hook_emojis(text, fallback_title=''):
    if not text:
        vt = (fallback_title or 'This Insane Engineering Build')[:55].strip()
        return f"This IMPOSSIBLE {vt} test went way too far! ⚡🔥"
    SAFE_EMOJIS = {'😱', '💀', '⚠️', '⚡', '🔥', '💣', '❌', '🛑'}
    return ''.join(
        ch for ch in text
        if ord(ch) < 128 or ch in SAFE_EMOJIS or '\u2018' <= ch <= '\u201d' or ch in '—–'
    ).strip()


def _condense_timed_lines(items):
    condensed, curr_t, buf = [], 0.0, []
    for t_start, txt in items:
        if txt and not txt.startswith('['):
            if t_start < 90.0:
                condensed.append(f"[{int(t_start//60):02d}:{int(t_start%60):02d}] {txt}")
                curr_t, buf = t_start, []
            elif t_start - curr_t >= 45.0 and buf:
                condensed.append(f"[{int(curr_t//60):02d}:{int(curr_t%60):02d}] {' '.join(buf)}")
                curr_t, buf = t_start, [txt]
            else:
                buf.append(txt)
    if buf:
        condensed.append(f"[{int(curr_t//60):02d}:{int(curr_t%60):02d}] {' '.join(buf)}")
    return '\n'.join(condensed)[:7500]


def get_initial_transcript(video_url, work_dir):
    print(f'🎙️ Sampling transcript for: {video_url}...')
    vid_id = extract_yt_id(video_url) or video_url
    try:
        from youtube_transcript_api import YouTubeTranscriptApi
        snippets = None
        try: snippets = YouTubeTranscriptApi().fetch(vid_id)
        except Exception:
            try: snippets = YouTubeTranscriptApi.get_transcript(vid_id)
            except Exception: pass
        if snippets:
            items = [
                (
                    getattr(s, 'start', None) if hasattr(s, 'start') else s.get('start', 0.0),
                    (getattr(s, 'text', None) if hasattr(s, 'text') else s.get('text', '')).strip()
                )
                for s in snippets
            ]
            res = _condense_timed_lines(items)
            if len(res) > 100:
                print(f"✓ Sampled {len(snippets)} snippets via YouTubeTranscriptApi.")
                return res
    except Exception:
        pass

    for old_f in work_dir.glob('initial_subs*'):
        try: os.remove(old_f)
        except Exception: pass
    cmd_subs = ['yt-dlp', '--write-auto-subs', '--sub-lang', 'en,en-orig', '--sub-format', 'json3', '--skip-download', '--no-warnings', '-o', str(work_dir / 'initial_subs.%(ext)s'), video_url]
    try:
        subprocess.run(cmd_subs, capture_output=True, text=True, timeout=35)
    except Exception:
        pass
    json3_files = list(work_dir.glob('initial_subs*.json3'))
    if json3_files:
        try:
            events = json.loads(json3_files[0].read_text(encoding='utf-8')).get('events', [])
            items = [(e.get('tStartMs', 0) / 1000.0, ''.join(seg.get('utf8', '') for seg in e.get('segs', [])).strip()) for e in events]
            res = _condense_timed_lines(items)
            if len(res) > 100:
                print(f"✓ Sampled auto-subs via yt-dlp fallback.")
                return res
        except Exception:
            pass
    return None


def get_media_duration(file_path):
    try:
        cmd = ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(file_path)]
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=15)
        if res.returncode == 0 and res.stdout.strip():
            return float(res.stdout.strip())
    except Exception:
        pass
    return 0.0


def download_clip_section(video_url, start_s, dur_s, out_path):
    print(f'⬇️ Acquiring {dur_s/60:.1f}m HD clip ({start_s:.0f}s -> {start_s+dur_s:.0f}s)...')
    if os.path.exists(out_path):
        try: os.remove(out_path)
        except Exception: pass
    temp_full = str(Path(out_path).parent / f'temp_full_{int(time.time())}.mp4')

    def ok_file():
        return os.path.exists(out_path) and os.path.getsize(out_path) > (30000 if dur_s < 45 else 400000)

    def cut_from_full(src):
        if not os.path.exists(src) or os.path.getsize(src) < 100000:
            return False
        for c_args in [['-c:v', 'copy', '-c:a', 'copy'], ['-c:v', 'libx264', '-preset', 'ultrafast', '-c:a', 'aac']]:
            try:
                subprocess.run(['ffmpeg', '-y', '-ss', str(start_s), '-to', str(start_s + dur_s), '-i', src, *c_args, out_path], capture_output=True, check=True)
                if ok_file():
                    return True
            except Exception:
                pass
        return False

    try:
        if download_hd_via_cascade(video_url, temp_full, COOKIE_PATH, min_bytes=400000):
            if cut_from_full(temp_full):
                print(f"✓ Extracted HD section ({os.path.getsize(out_path)/(1024*1024):.1f} MB)")
                return out_path
    finally:
        if os.path.exists(temp_full):
            try: os.remove(temp_full)
            except Exception: pass

    cmd3 = ['yt-dlp', '--no-warnings', '--download-sections', f"*{int(start_s)}-{int(start_s + dur_s + 1)}", '-S', 'res:1080,ext:mp4:m4a', '--merge-output-format', 'mp4', '-o', out_path, '--force-overwrites', video_url]
    try:
        subprocess.run(cmd3, capture_output=True, text=True, timeout=120)
        if ok_file():
            return out_path
    except Exception:
        pass
    return None


def prepare_mirrored_source(has_hook, hook_path, story_path, out_path):
    """Hook and Story Arc stay in original orientation (NO hflip)."""
    if has_hook and os.path.exists(hook_path) and os.path.getsize(hook_path) > 30000:
        print('🔗 Stitching Hook + Story Arc (Original Orientation)...')
        flt = (
            "[0:v]fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1[v0];"
            "[1:v]fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1[v1];"
            "[0:a]aformat=sample_rates=44100:channel_layouts=stereo[a0];"
            "[1:a]aformat=sample_rates=44100:channel_layouts=stereo[a1];"
            "[v0][a0][v1][a1]concat=n=2:v=1:a=1[v][a]"
        )
        cmd = ['ffmpeg', '-y', '-i', hook_path, '-i', story_path, '-filter_complex', flt, '-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '18', '-threads', '4', '-c:a', 'aac', '-b:a', '192k', out_path]
    else:
        print('🪞 Normalizing direct Story Arc (Original Orientation)...')
        vf = 'fps=30,scale=1920:1080:force_original_aspect_ratio=decrease,pad=1920:1080:(ow-iw)/2:(oh-ih)/2,setsar=1'
        cmd = ['ffmpeg', '-y', '-i', story_path, '-vf', vf, '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '18', '-threads', '4', '-c:a', 'aac', '-b:a', '192k', out_path]
    subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    return out_path


def compute_dual_speed_timeline(raw_duration, speech_ranges, speech_speed=1.14, montage_speed=2.0, min_silent_gap=6.0, max_segments=20):
    """Partitions [0, raw_duration] into SPEECH blocks (1.14x) and SILENT montage blocks (2.0x)."""
    if not speech_ranges or raw_duration <= 1.0:
        d = max(1.0, raw_duration)
        return [{'start': 0.0, 'end': d, 'speed': speech_speed, 'type': 'SPEECH', 'out_start': 0.0, 'out_end': round(d / speech_speed, 4)}]

    sorted_sp = sorted([(max(0.0, s), min(raw_duration, e)) for s, e in speech_ranges if e > s])
    merged_sp = []
    for s, e in sorted_sp:
        if not merged_sp:
            merged_sp.append([s, e])
        elif s - merged_sp[-1][1] < min_silent_gap:
            merged_sp[-1][1] = max(merged_sp[-1][1], e)
        else:
            merged_sp.append([s, e])

    for b in merged_sp:
        b[0] = max(0.0, b[0] - 0.25)
        b[1] = min(raw_duration, b[1] + 0.25)

    intervals = []
    cursor = 0.0
    for s, e in merged_sp:
        if s - cursor >= min_silent_gap:
            intervals.append({'start': cursor, 'end': s, 'speed': montage_speed, 'type': 'SILENT'})
        else:
            s = cursor
        if intervals and intervals[-1]['type'] == 'SPEECH':
            intervals[-1]['end'] = e
        else:
            intervals.append({'start': s, 'end': e, 'speed': speech_speed, 'type': 'SPEECH'})
        cursor = e

    if raw_duration - cursor >= min_silent_gap:
        intervals.append({'start': cursor, 'end': raw_duration, 'speed': montage_speed, 'type': 'SILENT'})
    elif intervals and intervals[-1]['type'] == 'SPEECH':
        intervals[-1]['end'] = raw_duration

    while len(intervals) > max_segments:
        smallest_sil = min((i for i, seg in enumerate(intervals) if seg['type'] == 'SILENT'), key=lambda i: intervals[i]['end'] - intervals[i]['start'], default=None)
        if smallest_sil is None:
            break
        intervals[smallest_sil]['speed'] = speech_speed
        intervals[smallest_sil]['type'] = 'SPEECH'
        compact = []
        for seg in intervals:
            if compact and compact[-1]['type'] == 'SPEECH' and seg['type'] == 'SPEECH':
                compact[-1]['end'] = seg['end']
            else:
                compact.append(seg)
        intervals = compact

    out_cursor = 0.0
    for seg in intervals:
        dur = max(0.1, seg['end'] - seg['start'])
        seg['out_start'] = round(out_cursor, 4)
        out_cursor += dur / seg['speed']
        seg['out_end'] = round(out_cursor, 4)
    return intervals


def remap_word_timestamps(words, timeline):
    """Maps original Whisper word timestamps cleanly onto the dual-speed modulated timeline."""
    remapped = []
    idx = 0
    n = len(timeline)
    for w in words:
        t0, t1 = w['start'], w['end']
        while idx < n - 1 and t0 >= timeline[idx]['end']:
            idx += 1
        seg = timeline[idx]
        s_new = seg['out_start'] + max(0.0, t0 - seg['start']) / seg['speed']
        e_new = seg['out_start'] + max(0.0, min(t1, seg['end']) - seg['start']) / seg['speed']
        if e_new > s_new:
            remapped.append({'word': w['word'], 'start': round(s_new, 2), 'end': round(e_new, 2)})
    return remapped


def apply_dual_speed_pacing(in_video, out_video, speech_ranges, words, max_final_s=1080.0):
    """
    OOM-Proof Dual-Speed Engine:
      Uses fast input-seeking (-ss BEFORE -i) per segment so FFmpeg holds <120MB RAM
      even on 21-minute HD videos (eliminates Kaggle SIGKILL OOM crashes forever),
      then joins segments via zero-RAM concat demuxer (-c copy).
    """
    raw_dur = get_media_duration(in_video)
    timeline = compute_dual_speed_timeline(raw_dur, speech_ranges, SPEECH_SPEED, MONTAGE_SPEED, SILENT_GAP_MIN_S)
    silent_cnt = sum(1 for x in timeline if x['type'] == 'SILENT')
    print(f"⚡ OOM-Proof Dual-Speed Engine: {len(timeline)} block(s) ({silent_cnt} silent @ {MONTAGE_SPEED}x, speech @ {SPEECH_SPEED}x)...")

    if len(timeline) == 1:
        spd = timeline[0]['speed']
        flt = f"[0:v]setpts=(PTS-STARTPTS)/{spd:.4f},fps=30[v];[0:a]atempo={spd:.4f},aformat=sample_rates=44100:channel_layouts=stereo[a]"
        cmd = ['ffmpeg', '-y', '-i', in_video, '-filter_complex', flt]
        if timeline[0]['out_end'] > max_final_s:
            cmd.extend(['-t', f"{max_final_s:.2f}"])
        cmd.extend(['-map', '[v]', '-map', '[a]', '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '18', '-threads', '4', '-c:a', 'aac', '-b:a', '192k', out_video])
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    else:
        seg_dir = Path(out_video).parent / 'dual_segs'
        seg_dir.mkdir(exist_ok=True, parents=True)
        seg_files = []
        cum_out = 0.0
        try:
            for i, seg in enumerate(timeline):
                if cum_out >= max_final_s:
                    break
                s, e, spd = seg['start'], seg['end'], seg['speed']
                dur_in = max(0.2, e - s)
                remain_out = max_final_s - cum_out
                if (dur_in / spd) > remain_out:
                    dur_in = max(0.2, remain_out * spd)
                seg_p = str(seg_dir / f'seg_{i:03d}.ts')
                cmd_seg = [
                    'ffmpeg', '-y',
                    '-ss', f"{s:.3f}",
                    '-t', f"{dur_in:.3f}",
                    '-i', in_video,
                    '-vf', f"setpts=(PTS-STARTPTS)/{spd:.4f},fps=30,setsar=1",
                    '-af', f"atempo={spd:.4f},aformat=sample_rates=44100:channel_layouts=stereo",
                    '-c:v', 'libx264', '-preset', 'ultrafast', '-crf', '18', '-pix_fmt', 'yuv420p', '-threads', '2',
                    '-c:a', 'aac', '-b:a', '192k',
                    '-f', 'mpegts',
                    seg_p
                ]
                subprocess.run(cmd_seg, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
                seg_files.append(seg_p)
                cum_out += dur_in / spd

            list_txt = seg_dir / 'concat_list.txt'
            list_txt.write_text('\n'.join(f"file '{Path(p).resolve()}'" for p in seg_files) + '\n', encoding='utf-8')
            subprocess.run(['ffmpeg', '-y', '-f', 'concat', '-safe', '0', '-i', str(list_txt), '-c', 'copy', '-bsf:a', 'aac_adtstoasc', out_video], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        finally:
            for p_tmp in seg_files:
                try: os.remove(p_tmp)
                except Exception: pass
            try:
                if (seg_dir / 'concat_list.txt').exists():
                    os.remove(seg_dir / 'concat_list.txt')
                seg_dir.rmdir()
            except Exception:
                pass

    new_dur = get_media_duration(out_video)
    remapped_words = [w for w in remap_word_timestamps(words, timeline) if w['end'] <= new_dur]
    print(f"✓ Speed-modulated clip ready: {new_dur/60:.2f} mins ({len(remapped_words)} synced words)")
    return out_video, remapped_words, new_dur


def generate_ass_from_whisper_words(words, out_path, top_hook=None, duration_s=None, max_words=3, y_pos=1345):
    def fmt_ass(s):
        h, m, sec, cs = int(s//3600), int((s%3600)//60), int(s%60), int(round((s-int(s))*100))
        return f"{h}:{m:02d}:{sec:02d}.{min(cs, 99):02d}"

    chunks, curr = [], []
    for w in words:
        if not curr:
            curr.append(w)
        else:
            gap = w['start'] - curr[-1]['end']
            dur = w['end'] - curr[0]['start']
            if len(curr) >= max_words or gap > 0.35 or dur > 1.8:
                chunks.append({'start': curr[0]['start'], 'end': curr[-1]['end'], 'text': ' '.join([x['word'] for x in curr]).upper()})
                curr = [w]
            else:
                curr.append(w)
    if curr:
        chunks.append({'start': curr[0]['start'], 'end': curr[-1]['end'], 'text': ' '.join([x['word'] for x in curr]).upper()})

    for i in range(len(chunks) - 1):
        if chunks[i]['end'] > chunks[i+1]['start']:
            chunks[i]['end'] = chunks[i+1]['start']

    hdr = """[Script Info]
Title: Crazy Builds 9:16 Reels Subtitles with Top Shocking Hook
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,DejaVu Sans,65,&H0000FFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,2,0,1,5,3,5,40,40,0,1
Style: TopHook,DejaVu Sans,48,&H00FFFFFF,&H00FFFFFF,&H00000000,&H90000000,-1,0,0,0,100,100,1,0,1,5,3,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ev = []
    if top_hook:
        wrapped = r'\N'.join(textwrap.wrap(top_hook.strip(), width=28))
        end_h = fmt_ass(duration_s or 1080.0)
        ev.append(f"Dialogue: 1,0:00:00.00,{end_h},TopHook,,0,0,0,,{{\\pos(540,290)\\an5\\q2}}{wrapped}")

    for c in chunks:
        st, et = max(0.0, c['start']), max(0.1, c['end'])
        if (et - st) < 0.12: continue
        ev.append(f"Dialogue: 0,{fmt_ass(st)},{fmt_ass(et)},Default,,0,0,0,,{{\\pos(540,{y_pos})\\c&H00FFFF&}}{c['text']}")

    Path(out_path).write_text(hdr + '\n'.join(ev) + '\n', encoding='utf-8')
    return out_path


def download_youtube_thumbnail(video_url, out_thumb_path):
    vid_id = extract_yt_id(video_url)
    if not vid_id:
        return None
    for res_name in ['maxresdefault.jpg', 'sddefault.jpg', 'hqdefault.jpg']:
        try:
            r = requests.get(f"https://i.ytimg.com/vi/{vid_id}/{res_name}", timeout=10)
            if r.status_code == 200 and len(r.content) > 5000:
                Path(out_thumb_path).write_bytes(r.content)
                return out_thumb_path
        except Exception:
            pass
    return None


def render_final_9x16(clip_vid, ass_path, out_final, thumb_img_path=None):
    print('🎨 Rendering Category-1-Style Centered 9:16 Video with Glow Polish & Thumbnail Card...')
    ass_esc = str(Path(ass_path).resolve()).replace('\\', '/').replace(':', '\\:')
    if thumb_img_path and os.path.exists(thumb_img_path) and os.path.getsize(thumb_img_path) > 5000:
        flt = (
            f"[0:v]scale=1296:864:force_original_aspect_ratio=increase,crop=1080:720,setsar=1,pad=1080:1920:(ow-iw)/2:(oh-ih)/2-40:color=black[bg];"
            f"[1:v]scale=460:260:force_original_aspect_ratio=decrease,pad=464:264:2:2:color=white,setsar=1[thumb];"
            f"[bg][thumb]overlay=x=(W-w)/2:y=1405,ass='{ass_esc}',unsharp=3:3:0.6:3:3:0.3,eq=contrast=1.08:brightness=0.02:saturation=1.12[vout]"
        )
        cmd = ['ffmpeg', '-y', '-i', clip_vid, '-i', thumb_img_path, '-filter_complex', flt, '-map', '[vout]', '-map', '0:a', '-c:v', 'libx264', '-preset', 'superfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', out_final]
    else:
        vf = f"scale=1296:864:force_original_aspect_ratio=increase,crop=1080:720,setsar=1,pad=1080:1920:(ow-iw)/2:(oh-ih)/2-40:color=black,ass='{ass_esc}',unsharp=3:3:0.6:3:3:0.3,eq=contrast=1.08:brightness=0.02:saturation=1.12"
        cmd = ['ffmpeg', '-y', '-i', clip_vid, '-vf', vf, '-c:v', 'libx264', '-preset', 'superfast', '-crf', '20', '-pix_fmt', 'yuv420p', '-c:a', 'aac', '-b:a', '192k', out_final]
    _run_ffmpeg_live(cmd, src_hint=clip_vid)
    print(f'🎉 Final Video Ready: {out_final} ({os.path.getsize(out_final)/(1024*1024):.1f} MB)')
    return out_final


def get_existing_fb_scheduled_ts(page_id, page_token):
    taken = []
    if not page_id or not page_token or str(page_id).startswith('YOUR_'):
        return taken
    try:
        u = f"https://graph.facebook.com/v20.0/{page_id}/scheduled_posts?fields=id,scheduled_publish_time&limit=50&access_token={page_token}"
        r = requests.get(u, timeout=15)
        if r.status_code == 200:
            for sv in r.json().get('data', []):
                st = sv.get('scheduled_publish_time')
                if st:
                    taken.append(int(st))
    except Exception:
        pass
    return taken


def pick_next_publish_slot(target_utc_hms, batch_idx, reserved_ts, existing_sched_ts=None, min_lead_min=15, min_gap_hours=4.0):
    now_utc = datetime.now(timezone.utc)
    now_ts = int(now_utc.timestamp())
    base_day = now_utc.replace(hour=0, minute=0, second=0, microsecond=0)
    all_taken = sorted([int(x) for x in (existing_sched_ts or []) + list(reserved_ts)])
    min_gap_s = int(min_gap_hours * 3600)
    min_lead_s = int(min_lead_min * 60)

    pool = []
    for d_off in range(0, 5):
        day_dt = base_day + timedelta(days=d_off)
        for th, tm in sorted(target_utc_hms):
            pool.append(day_dt.replace(hour=th, minute=tm))
    pool.sort()

    def _is_clear(cand_ts):
        return all(abs(cand_ts - t) >= min_gap_s for t in all_taken)

    if batch_idx == 0 and not reserved_ts:
        passed_today = any(base_day <= dt < now_utc for dt in pool)
        upcoming_slots = [int(dt.timestamp()) for dt in pool if int(dt.timestamp()) >= now_ts + min_lead_s]
        first_upcoming = upcoming_slots[0] if upcoming_slots else (now_ts + min_gap_s + 3600)
        if passed_today and _is_clear(now_ts) and (first_upcoming - now_ts) >= min_gap_s:
            return None

    for dt in pool:
        cand_ts = int(dt.timestamp())
        if cand_ts >= now_ts + min_lead_s and _is_clear(cand_ts):
            return cand_ts

    cand_ts = now_ts + min_lead_s + min_gap_s
    while not _is_clear(cand_ts):
        cand_ts += min_gap_s
    return cand_ts


def upload_to_facebook_chunked(video_path, page_id, page_token, title, description, scheduled_ts=None):
    if not page_id or not page_token or str(page_id).startswith('YOUR_'):
        print('ℹ️ Facebook Page credentials are currently placeholders. Video rendered cleanly and ready to publish!')
        return None, None
    fb_url = f"https://graph.facebook.com/v20.0/{page_id}/videos"
    file_size = os.path.getsize(video_path)
    print(f"🚀 Uploading {file_size/(1024*1024):.1f} MB video via 15 MB Resumable Chunked Protocol...")
    r_start = requests.post(fb_url, data={'upload_phase': 'start', 'file_size': file_size, 'access_token': page_token}, timeout=30)
    res_start = r_start.json()
    if r_start.status_code != 200 or 'upload_session_id' not in res_start:
        print(f"⚠️ Facebook start error: {res_start}")
        return None, None

    session_id = res_start['upload_session_id']
    video_id = res_start['video_id']
    start_offset = int(res_start.get('start_offset', 0))
    chunk_size = 15 * 1024 * 1024

    with open(video_path, 'rb') as f:
        while start_offset < file_size:
            f.seek(start_offset)
            chunk = f.read(chunk_size)
            r_t = requests.post(
                fb_url,
                data={'upload_phase': 'transfer', 'upload_session_id': session_id, 'start_offset': start_offset, 'access_token': page_token},
                files={'video_file_chunk': ('chunk.mp4', chunk, 'application/octet-stream')},
                timeout=180
            )
            res_t = r_t.json()
            if r_t.status_code != 200:
                print(f"❌ Transfer error at {start_offset}: {res_t}")
                return None, None
            start_offset = int(res_t.get('start_offset', start_offset + len(chunk)))
            print(f"  • Upload progress: {min(100.0, start_offset / file_size * 100.0):.1f}%")

    fin_payload = {'upload_phase': 'finish', 'upload_session_id': session_id, 'title': title, 'description': description, 'access_token': page_token}
    used_sched = None
    if scheduled_ts and int(scheduled_ts) >= int(time.time()) + 660:
        fin_payload['published'] = 'false'
        fin_payload['scheduled_publish_time'] = str(int(scheduled_ts))
        used_sched = int(scheduled_ts)
    r_fin = requests.post(fb_url, data=fin_payload, timeout=60).json()
    if not r_fin.get('success') and used_sched:
        print(f"⚠️ Schedule fallback to immediate ({r_fin})")
        fin_payload.pop('published', None)
        fin_payload.pop('scheduled_publish_time', None)
        used_sched = None
        r_fin = requests.post(fb_url, data=fin_payload, timeout=60).json()
    if r_fin.get('success'):
        print(f"🎉 Published/Scheduled on Facebook: https://www.facebook.com/{video_id}")
        return video_id, used_sched
    print(f"⚠️ Facebook finish warning: {r_fin}")
    return None, None


def _run_ffmpeg_live(cmd, src_hint=None, total_dur_s=0.0):
    """Runs ffmpeg with -progress pipe:1 and prints live [render] % every 2s."""
    dur = float(total_dur_s or 0.0)
    if dur <= 0 and src_hint and os.path.exists(src_hint):
        try:
            _out = subprocess.check_output(
                ['ffprobe', '-v', 'error', '-show_entries', 'format=duration', '-of', 'default=noprint_wrappers=1:nokey=1', str(src_hint)],
                text=True, timeout=15
            ).strip()
            dur = float(_out)
        except Exception:
            dur = 0.0
    # Inject -progress pipe:1 -nostats -loglevel error right before output file
    prog_cmd = list(cmd[:-1]) + ['-progress', 'pipe:1', '-nostats', '-loglevel', 'error', cmd[-1]]
    p = subprocess.Popen(
        prog_cmd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        text=True,
        encoding='utf-8',
        errors='replace',
        bufsize=1,
    )
    last_t = 0.0
    out_ms = 0
    spd = ''
    def _fmt(sec):
        sec = max(0, int(sec))
        m, s = divmod(sec, 60)
        h, m = divmod(m, 60)
        return f'{h}:{m:02d}:{s:02d}' if h else f'{m:02d}:{s:02d}'
    assert p.stdout is not None
    for ln in p.stdout:
        ln = ln.strip()
        if ln.startswith('out_time_us='):
            try: out_ms = int(ln.split('=', 1)[1]) // 1000
            except Exception: pass
        elif ln.startswith('out_time_ms='):
            try: out_ms = int(ln.split('=', 1)[1]) // 1000
            except Exception: pass
        elif ln.startswith('speed='):
            spd = ln.split('=', 1)[1].strip()
        elif ln.startswith('progress='):
            now_t = time.time()
            cur_s = out_ms / 1000.0
            done_flag = ln.endswith('end')
            if done_flag or (now_t - last_t) >= 2.0:
                last_t = now_t
                if dur > 0:
                    pct = 100.0 if done_flag else min(99.9, (cur_s / dur) * 100.0)
                    print(f'[render] {pct:.1f}% ({_fmt(cur_s)} / {_fmt(dur)}) speed={spd or "..."}', flush=True)
                else:
                    print(f'[render] {_fmt(cur_s)} speed={spd or "..."}', flush=True)
    stderr_txt = p.stderr.read() if p.stderr else ''
    rc = p.wait()
    if rc != 0:
        raise subprocess.CalledProcessError(rc, cmd, stderr=stderr_txt)

# --- CELL 4 ---
# 🎬 Step 4: Fast Full-Video Pipeline (15 Channels • Full Video minus Last 2m • Giant Shadow-Panels Thumbnails • Zero Hook/Whisper • Same YT Title + AI Cleaned Desc)
import smtplib
from email.mime.multipart import MIMEMultipart
from email.mime.text import MIMEText

DAILY_VIDEO_COUNT = int(os.environ.get('BUILDS_DAILY_COUNT', '2'))
TARGET_UTC_SLOTS = [(2, 45), (14, 45)]  # 08:15 AM & 08:15 PM IST
TRIM_END_S = 120.0  # Cut ONLY last 2 minutes

def _regex_clean_desc(raw_desc, channel_names=None):
    txt = str(raw_desc or '')
    # Remove URLs, domains, emails, social handles
    txt = re.sub(r'https?://\S+', '', txt, flags=re.I)
    txt = re.sub(r'\bwww\.\S+', '', txt, flags=re.I)
    txt = re.sub(r'\b(?:youtu\.be|bit\.ly|t\.me|discord\.gg|linktr\.ee|patreon\.com|instagram\.com|twitter\.com|x\.com|facebook\.com|tiktok\.com|gofundme\.com)/\S*', '', txt, flags=re.I)
    txt = re.sub(r'\S+@\S+\.\S+', '', txt)
    txt = re.sub(r'@[A-Za-z0-9_.-]+', '', txt)
    drop_kw = (
        'subscribe', 'patreon', 'merch', 'sponsor', 'discount', 'promo code',
        'use code', 'affiliate', 'follow us', 'follow me', 'business inquir',
        'click the link', 'link in bio', 'link below', 'check out our', 'join our discord',
        'paypal', 'venmo', 'cashapp', 'buy me a coffee', 'sign up for', 'free trial',
        'for licensing', 'support the channel', 'become a member', 'hit the bell',
    )
    names = [n.strip() for n in (channel_names or []) if n and len(n.strip()) >= 3]
    out_lines = []
    for ln in txt.splitlines():
        s = ln.strip()
        low = s.lower()
        if not s:
            if out_lines and out_lines[-1] != '':
                out_lines.append('')
            continue
        if any(k in low for k in drop_kw):
            continue
        for nm in names:
            s = re.sub(re.escape(nm), '', s, flags=re.I)
        s = re.sub(r'\s{2,}', ' ', s).strip(' -|:•')
        if s:
            out_lines.append(s)
    res = '\n'.join(out_lines).strip()
    return res[:3500]


def _load_yt_info_json(dl_path):
    p = Path(dl_path)
    for cand in (p.with_suffix('.info.json'), p.parent / f'{p.stem}.info.json'):
        if cand.exists():
            try:
                return json.loads(cand.read_text(encoding='utf-8', errors='replace'))
            except Exception:
                pass
    return {}


def _ai_clean_description(raw_desc, yt_title, channel_names, groq_keys, fallback_tags):
    cleaned_base = _regex_clean_desc(raw_desc, channel_names)
    if not cleaned_base:
        return f"{yt_title}\n\n{fallback_tags}".strip()
    prompt = (
        "You are cleaning a YouTube video description for Facebook.\n"
        "STRICT RULES:\n"
        "1. Keep the EXACT original meaning, story, and style of the description — DO NOT rewrite or invent facts.\n"
        "2. ONLY REMOVE: all URLs/links/domains, emails, phone numbers, @handles, sponsor/promo/discount/merch/patreon lines, "
        "subscribe/follow/bell calls-to-action, and ALL other creators'/channel/podcast names"
        + (f" (especially: {', '.join(channel_names[:4])})" if channel_names else "")
        + ".\n"
        "3. Return ONLY valid JSON: {\"description\": \"<cleaned text>\"}"
    )
    user_msg = f"Title: {yt_title}\n\nOriginal Description:\n{cleaned_base[:3500]}"
    if groq_keys:
        print("🤖 AI cleaning YouTube description (removing links & other channel names)...", flush=True)
        for key in list(groq_keys):
            for model in ('llama-3.3-70b-versatile', 'llama-3.1-8b-instant'):
                try:
                    r = requests.post(
                        'https://api.groq.com/openai/v1/chat/completions',
                        headers={'Authorization': f'Bearer {key}', 'Content-Type': 'application/json'},
                        json={
                            'model': model,
                            'messages': [{'role': 'system', 'content': prompt}, {'role': 'user', 'content': user_msg}],
                            'temperature': 0.1,
                            'response_format': {'type': 'json_object'},
                        },
                        timeout=25,
                    )
                    if r.status_code == 200:
                        txt = r.json()['choices'][0]['message']['content']
                        parsed = json.loads(txt)
                        ai_desc = str(parsed.get('description', '')).strip()
                        if ai_desc:
                            # Final safety regex pass so ZERO links/names ever leak
                            final_desc = _regex_clean_desc(ai_desc, channel_names)
                            if final_desc:
                                return f"{final_desc}\n\n{fallback_tags}".strip()
                    elif r.status_code in (401, 403):
                        break
                except Exception:
                    continue
    return f"{cleaned_base}\n\n{fallback_tags}".strip()


def _render_shadow_style_9x16(raw_vid, out_final, thumb_img_path=None, trim_end_s=120.0, full_dur_s=0.0):
    """Exact Shadow Panels Hindi 1080x1920 layout — giant full thumbnails top+bottom, ZERO hook text, FULL video minus last 2 mins!"""
    t0 = time.time()
    dur = float(full_dur_s or 0.0)
    if dur <= 0:
        dur = get_media_duration(raw_vid)
    use_dur = max(30.0, dur - float(trim_end_s)) if dur > (float(trim_end_s) + 30.0) else dur
    print(f"🎬 Rendering Fast 1080x1920 (Shadow Panels layout • Full - 2m = {use_dur/60:.1f}m • Zero Hook/Whisper)...", flush=True)
    cap_args = ['-t', f'{use_dur:.2f}'] if use_dur < (dur - 0.5) else []
    bg_png = str(WORK_DIR / '_canvas_bg.png')
    if thumb_img_path and os.path.exists(thumb_img_path) and os.path.getsize(thumb_img_path) > 4000:
        bg_flt = (
            'scale=1080:656:force_original_aspect_ratio=increase:flags=bicubic,'
            'crop=1080:656,setsar=1,split=2[top][bot];'
            'color=c=black:s=1080x608[mid];'
            '[top][mid][bot]vstack=inputs=3,format=yuv420p'
        )
        subprocess.run(['ffmpeg', '-y', '-i', thumb_img_path, '-filter_complex', bg_flt, '-frames:v', '1', bg_png], check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        flt = (
            '[0:v]scale=1296:730:force_original_aspect_ratio=increase:flags=bicubic,crop=1080:608,setsar=1[vid];'
            '[1:v][vid]overlay=0:656:repeatlast=1,format=yuv420p[vout]'
        )
        cmd = [
            'ffmpeg', '-y', '-i', raw_vid, '-i', bg_png,
            *cap_args,
            '-filter_complex', flt, '-map', '[vout]', '-map', '0:a?',
            '-c:v', 'libx264', '-preset', 'superfast', '-crf', '20', '-maxrate', '4500k', '-bufsize', '9000k', '-threads', '0',
            '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', '-shortest', out_final
        ]
    else:
        vf = 'scale=1296:730:force_original_aspect_ratio=increase:flags=bicubic,crop=1080:608,setsar=1,pad=1080:1920:0:656:color=black,format=yuv420p'
        cmd = [
            'ffmpeg', '-y', '-i', raw_vid, *cap_args, '-vf', vf,
            '-c:v', 'libx264', '-preset', 'superfast', '-crf', '20', '-maxrate', '4500k', '-bufsize', '9000k', '-threads', '0',
            '-c:a', 'aac', '-b:a', '128k', '-movflags', '+faststart', out_final
        ]
    _run_ffmpeg_live(cmd, src_hint=raw_vid, total_dur_s=use_dur)
    print(f"🎉 Fast 9:16 Video Ready in {time.time() - t0:.1f}s ({os.path.getsize(out_final)/(1024*1024):.1f} MB)", flush=True)
    return out_final, use_dur

posted_keys, history_records = load_master_posted_history(FB_PAGE_ID, FB_PAGE_ACCESS_TOKEN)
existing_sched_ts = get_existing_fb_scheduled_ts(FB_PAGE_ID, FB_PAGE_ACCESS_TOKEN)
candidates = get_candidate_videos(TARGET_CHANNELS, posted_keys, fresh_hours=FRESH_HOURS_WINDOW, min_raw_dur=180.0)

used_vids = set()
reserved_ts = []
uploaded_count = 0

def _cleanup_builds(clear_parts=True):
    for p in list(WORK_DIR.glob('*')):
        if not p.is_file():
            continue
        if p.name in ('cookies.txt', LOCAL_HISTORY_FILE.name):
            continue
        if not clear_parts and ('.part' in p.name or p.name.startswith('temp_full_dl')):
            continue
        try: p.unlink()
        except Exception: pass

for batch_idx in range(DAILY_VIDEO_COUNT):
    print(f"\n{'='*70}\n⚡ [Impossible Builds] Processing Daily Video {batch_idx + 1}/{DAILY_VIDEO_COUNT} (Full - 2m Fast Mode)\n{'='*70}")
    temp_full = str(WORK_DIR / 'temp_full_dl.mp4')
    selected = None
    yt_info = {}
    actual_full_dur = 0.0

    for cand in candidates:
        vid_id = cand['video_id']
        v_url, v_title = cand['url'], cand['title']
        if vid_id in used_vids or is_video_already_posted(v_url, v_title, posted_keys):
            continue
        print(f"\n🎬 Evaluating [{cand.get('tier', 'selected')}]: {v_title}")
        _cleanup_builds(clear_parts=True)

        dl_full = download_hd_via_cascade(v_url, temp_full, COOKIE_PATH, min_bytes=400000)
        used_vids.add(vid_id)
        if not dl_full or not os.path.exists(temp_full):
            print("⚠️ Download failed; cooling down 4s and trying next build...")
            time.sleep(4)
            continue

        actual_full_dur = get_media_duration(temp_full)
        if actual_full_dur < 180.0:
            print(f"⚠️ Source too short ({actual_full_dur:.1f}s < 180s), skipping...")
            _cleanup_builds(clear_parts=True)
            continue

        yt_info = _load_yt_info_json(temp_full)
        selected = cand
        print(f"✓ Full video downloaded ({actual_full_dur/60:.1f}m) -> trimming last 2m only!")
        break

    if not selected:
        print(f"🛑 No suitable unposted video left for Builds #{batch_idx + 1}.")
        _cleanup_builds(clear_parts=True)
        break

    try:
        sel_title = (yt_info.get('title') or selected['title']).strip()
        thumb_file = str(WORK_DIR / 'thumbnail.jpg')
        download_youtube_thumbnail(selected['url'], thumb_file)

        ch_names = [
            yt_info.get('uploader', ''),
            yt_info.get('channel', ''),
            selected.get('channel', '').split('/')[-1],
        ]
        fb_title = sel_title[:255]
        fb_desc = _ai_clean_description(
            yt_info.get('description', ''),
            sel_title,
            ch_names,
            GROQ_KEYS,
            "#ImpossibleBuilds #Engineering #CrazyBuilds #DIY #ViralVideo",
        )

        final_mp4 = str(WORK_DIR / 'FINAL_CRAZY_BUILDS_9x16.mp4')
        _, final_dur = _render_shadow_style_9x16(
            temp_full, final_mp4, thumb_img_path=thumb_file, trim_end_s=TRIM_END_S, full_dur_s=actual_full_dur
        )
        try:
            if os.path.exists(temp_full):
                os.remove(temp_full)
        except Exception:
            pass

        sched_ts = pick_next_publish_slot(TARGET_UTC_SLOTS, batch_idx, reserved_ts, existing_sched_ts=existing_sched_ts, min_lead_min=15, min_gap_hours=4.0)
        fb_video_id, used_sched = upload_to_facebook_chunked(final_mp4, FB_PAGE_ID, FB_PAGE_ACCESS_TOKEN, fb_title, fb_desc, scheduled_ts=sched_ts)

        if fb_video_id:
            uploaded_count += 1
            reserved_ts.append(used_sched if used_sched else int(time.time()))
            posted_keys.add(selected['video_id'].lower())
            posted_keys.add(sel_title.strip().lower())
            sync_posted_id_to_github({
                'youtube_id': selected['video_id'],
                'channel': selected['channel'].split('/')[-1],
                'title': sel_title,
                'views_at_clip': selected['views'],
                'fb_video_id': fb_video_id,
                'posted_at_utc': datetime.now(timezone.utc).isoformat(),
                'clip_duration_s': round(final_dur, 1)
            }, history_records)

            if ALERT_GMAIL and ALERT_GMAIL_PASS:
                try:
                    ist_tz = timezone(timedelta(hours=5, minutes=30))
                    now_ist = datetime.now(ist_tz).strftime("%d %B %Y, %I:%M %p IST")
                    status_lbl = (f"Scheduled -> {datetime.fromtimestamp(used_sched, tz=ist_tz).strftime('%d %b %I:%M %p IST')}" if used_sched else f"LIVE ({now_ist})")
                    msg = MIMEMultipart('alternative')
                    msg['Subject'] = f"⚙️ [Impossible Builds #{batch_idx + 1}] {status_lbl} ⚡"
                    msg['From'] = f"Impossible Builds Bot <{ALERT_GMAIL}>"
                    msg['To'] = ALERT_GMAIL
                    msg.attach(MIMEText(f"Status: {status_lbl}\nTitle: {fb_title}\nDuration: {final_dur/60:.2f} mins (Full - 2m)\nLink: https://www.facebook.com/{fb_video_id}\n\n{fb_desc}", 'plain'))
                    with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=20) as srv:
                        srv.login(ALERT_GMAIL, ALERT_GMAIL_PASS)
                        srv.sendmail(ALERT_GMAIL, [ALERT_GMAIL], msg.as_string())
                except Exception as e:
                    print(f"⚠️ Email notification skipped: {e}")
    finally:
        _cleanup_builds(clear_parts=True)

print(f"\n✅ [Impossible Builds Daily Batch Complete] Uploaded/Scheduled {uploaded_count}/{DAILY_VIDEO_COUNT} videos!")
try:
    from pathlib import Path as _P
    _P('job_result.json').write_text(json.dumps({'page': 'Impossible Builds', 'uploaded': uploaded_count, 'target': DAILY_VIDEO_COUNT}), encoding='utf-8')
except Exception:
    pass
if uploaded_count == 0:
    try:
        _fm = MIMEText(f"Impossible Builds uploaded 0/{DAILY_VIDEO_COUNT} videos! Candidates queued: {len(candidates)}")
        _fm['Subject'] = '🚨 [Impossible Builds] Pipeline Failed (0 Videos)!'
        _fm['From'] = f"Impossible Builds Bot <{ALERT_GMAIL}>"
        _fm['To'] = ALERT_GMAIL
        with smtplib.SMTP_SSL('smtp.gmail.com', 465, timeout=20) as _srv:
            _srv.login(ALERT_GMAIL, ALERT_GMAIL_PASS)
            _srv.sendmail(ALERT_GMAIL, [ALERT_GMAIL], _fm.as_string())
    except Exception:
        pass
    sys.exit(2)
