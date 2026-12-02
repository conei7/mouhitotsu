# マップの保存を受けるサーバー。家の中のサーバー（Orange Pi）で動かす。
#   /api/health  生きているか
#   /api/maps    いまのマップを全部返す
#   /api/save    直したマップを受け取る。前の内容は history に残す
#   そのほか     GitHub Pages に置いたゲームとエディタをそのまま配る（取り置きあり）
# 家の Wi-Fi と Tailscale の中からは、そのまま保存できる。
# Cloudflare を通って外から来た保存は、合言葉（X-Gpp-Key）が合うものだけ受ける。
# ただし REMOTE_SAVE=open のときは、外からの保存も合言葉なしで受ける（作者が選んだ。2026-12-02）。
# 何度も送られて履歴で場所が埋まらないよう、外からの保存は1時間の数に上限を置く。
#   /api/pair    家の中からだけ呼べる。合言葉の入った公開エディタの URL を返す
# 外のエディタは /api/health の home を見て、家の Wi-Fi のエディタ（#pair 付き）へ案内する。
# そこで /api/pair を呼んで外のエディタへ戻り、止まっていた保存を送る。
import datetime
import hashlib
import hmac
import json
import os
import re
import secrets
import threading
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

DATA = Path(os.environ.get('DATA_DIR', '/app/data'))
CACHE = Path(os.environ.get('CACHE_DIR', '/tmp/gpp-cache'))
UPSTREAM = os.environ.get('UPSTREAM', 'https://conei7.github.io/mouhitotsu').rstrip('/')
PORT = int(os.environ.get('PORT', '8000'))
PUBLIC = os.environ.get('PUBLIC_ORIGIN', '').rstrip('/')   # 外から開くときの場所。無ければ外には出していない
HOME = os.environ.get('HOME_ORIGIN', '').rstrip('/')       # 家の Wi-Fi から開くときの場所。外のエディタが登録へ案内するのに使う
OPEN = os.environ.get('REMOTE_SAVE', '') == 'open'         # 外からの保存に合言葉を求めない
REMOTE_PER_HOUR = 600                                       # 外からの保存を1時間に受ける数。エディタは自動で保存するので多めにする
remote_saves = []                                           # 外から受けた保存の時刻
KEY = DATA / 'key.txt'
MAPS = DATA / 'maps'
HISTORY = DATA / 'history'
REJECTED = DATA / 'rejected'    # ぶつかって断った保存の中身
STATE = DATA / 'state.json'
PATH_OK = re.compile(r'^[A-Za-z0-9_\-]+(/[A-Za-z0-9_\-]+)*\.(txt|json)$')
MAX_BODY = 4 * 1024 * 1024
MAX_FILE = 256 * 1024
MAX_FILES = 800
RECHECK = 30          # 取り置きを GitHub Pages へ確かめ直すまでの秒数
lock = threading.Lock()
checked = {}          # 取り置きの名前 → 最後に確かめた時刻


def save_key():
    if not KEY.exists():
        KEY.write_text(secrets.token_urlsafe(24))
        KEY.chmod(0o600)
    return KEY.read_text().strip()


def load_state():
    if STATE.exists():
        return json.loads(STATE.read_text(encoding='utf-8'))
    return {'rev': 0, 'changed': {}}


def save_state(state):
    tmp = STATE.with_name('state.json.new')
    tmp.write_text(json.dumps(state, ensure_ascii=False), encoding='utf-8')
    tmp.replace(STATE)


def all_maps():
    out = {}
    if MAPS.exists():
        for p in sorted(MAPS.rglob('*')):
            if p.is_file():
                out[p.relative_to(MAPS).as_posix()] = p.read_text(encoding='utf-8')
    return out


def keep_rejected(body):
    """ぶつかって断った保存も、中身を rejected に残す。断った後に端末の側で消えても取り戻せる。新しい50件だけ残す"""
    REJECTED.mkdir(parents=True, exist_ok=True)
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    (REJECTED / (stamp + '.json')).write_text(json.dumps(body, ensure_ascii=False), encoding='utf-8')
    for old in sorted(REJECTED.glob('*.json'))[:-50]:
        old.unlink()


def apply_save(body):
    files = body.get('files')
    if not isinstance(files, list) or not files or len(files) > MAX_FILES:
        return 400, {'error': 'files が無いか、多すぎる'}
    for f in files:
        if not isinstance(f, dict) or not isinstance(f.get('path'), str) or not PATH_OK.match(f['path']):
            return 400, {'error': '名前が使えない: %r' % (f.get('path') if isinstance(f, dict) else f)}
        c = f.get('content')
        if c is not None and (not isinstance(c, str) or len(c.encode('utf-8')) > MAX_FILE):
            return 400, {'error': '中身が大きすぎる: ' + f['path']}
    with lock:
        state = load_state()
        base = body.get('base')
        if isinstance(base, int) and not body.get('force'):
            late = [f['path'] for f in files if state['changed'].get(f['path'], 0) > base]
            if late:
                keep_rejected(body)
                return 409, {'error': 'ほかの端末で先に直されている', 'paths': late, 'rev': state['rev']}
        rev = state['rev'] + 1
        stamp = datetime.datetime.now(datetime.timezone.utc).strftime('%Y%m%dT%H%M%SZ') + '-%05d' % rev
        for f in files:
            target = MAPS / f['path']
            if target.exists():
                keep = HISTORY / stamp / f['path']
                keep.parent.mkdir(parents=True, exist_ok=True)
                keep.write_bytes(target.read_bytes())
            if f['content'] is None:
                if target.exists():
                    target.unlink()
            else:
                target.parent.mkdir(parents=True, exist_ok=True)
                tmp = target.with_name(target.name + '.new')
                tmp.write_text(f['content'].replace('\r', ''), encoding='utf-8', newline='\n')
                tmp.replace(target)
            state['changed'][f['path']] = rev
        state['rev'] = rev
        state['last'] = {'at': stamp, 'note': str(body.get('note', ''))[:200], 'count': len(files)}
        save_state(state)
    return 200, {'rev': rev, 'count': len(files)}


def upstream(path):
    """GitHub Pages のファイルを取り置きから返す。(中身のパス, 種類, ETag) か None。"""
    key = hashlib.sha1(path.encode('utf-8')).hexdigest()
    body, meta = CACHE / key, CACHE / (key + '.json')
    now = datetime.datetime.now().timestamp()
    info = json.loads(meta.read_text()) if meta.exists() and body.exists() else None
    if info and now - checked.get(key, 0) < RECHECK:
        return body, info['type'], info['etag']
    req = urllib.request.Request(UPSTREAM + path, headers={'User-Agent': 'gpp-maps'})
    if info and info.get('etag'):
        req.add_header('If-None-Match', info['etag'])
    try:
        with urllib.request.urlopen(req, timeout=60) as r:
            data = r.read()
            info = {'type': r.headers.get('Content-Type', 'application/octet-stream'), 'etag': r.headers.get('ETag', '')}
        CACHE.mkdir(parents=True, exist_ok=True)
        tmp = body.with_name(key + '.new')
        tmp.write_bytes(data)
        tmp.replace(body)
        meta.write_text(json.dumps(info))
    except urllib.error.HTTPError as e:
        if e.code != 304:
            return None if e.code == 404 or not info else (body, info['type'], info['etag'])
    except Exception:
        if not info:
            raise
    checked[key] = now
    return body, info['type'], info['etag']


class Handler(BaseHTTPRequestHandler):
    protocol_version = 'HTTP/1.1'
    server_version = 'gpp-maps'

    def log_message(self, fmt, *args):
        if self.path.startswith('/api/save'):
            super().log_message(fmt, *args)

    def send(self, code, body=b'', ctype='application/json; charset=utf-8', extra=None):
        if isinstance(body, (dict, list)):
            body = json.dumps(body, ensure_ascii=False).encode('utf-8')
        self.send_response(code)
        self.send_header('Content-Type', ctype)
        self.send_header('Content-Length', str(len(body)))
        self.send_header('Cache-Control', 'no-cache')
        for k, v in (extra or {}).items():
            self.send_header(k, v)
        self.end_headers()
        if self.command != 'HEAD':
            self.wfile.write(body)

    def remote(self):
        # Cloudflare を通った要求には必ずこの見出しが付く。家の中から直接来た要求には付かない
        return any(self.headers.get(h) for h in ('Cf-Ray', 'Cf-Connecting-Ip', 'X-Forwarded-For'))

    def do_GET(self):
        path = self.path.split('?', 1)[0].split('#', 1)[0]
        if path == '/api/health':
            return self.send(200, {'ok': True, 'rev': load_state()['rev'], 'remote': self.remote(), 'public': PUBLIC, 'home': HOME, 'open': OPEN})
        if path == '/api/pair':
            if self.remote():
                return self.send(403, {'error': '家の Wi-Fi から開いたときだけ使える'})
            if not PUBLIC:
                return self.send(404, {'error': '外には出していない'})
            return self.send(200, {'url': PUBLIC + '/editor/#k=' + save_key()})
        if path == '/api/maps':
            with lock:
                state = load_state()
                return self.send(200, {'rev': state['rev'], 'last': state.get('last'), 'files': all_maps()})
        if path.startswith('/api/'):
            return self.send(404, {'error': 'そういう呼び出しは無い'})
        if path.endswith('/'):
            path += 'index.html'
        if '..' in path or '\\' in path or not re.match(r'^/[A-Za-z0-9_\-./%]+$', path):
            return self.send(400, {'error': '名前が使えない'})
        try:
            found = upstream(path)
        except Exception as e:
            return self.send(502, {'error': 'GitHub Pages から読めない: %s' % e})
        if not found:
            return self.send(404, b'not found', 'text/plain')
        body, ctype, etag = found
        if etag and self.headers.get('If-None-Match') == etag:
            self.send_response(304)
            self.send_header('ETag', etag)
            self.send_header('Content-Length', '0')
            self.end_headers()
            return
        self.send(200, body.read_bytes(), ctype, {'ETag': etag} if etag else None)

    do_HEAD = do_GET

    def do_POST(self):
        self.close_connection = True   # 断ったときに、読んでいない本文を次の要求と取り違えない
        if self.path.split('?', 1)[0] != '/api/save':
            return self.send(404, {'error': 'そういう呼び出しは無い'})
        # よそのページからの書き込みを断る
        origin = self.headers.get('Origin')
        if origin and origin != PUBLIC and origin.split('://', 1)[-1] != self.headers.get('Host', ''):
            return self.send(403, {'error': 'このページからは保存できない'})
        if self.remote():
            if not OPEN and not hmac.compare_digest(self.headers.get('X-Gpp-Key', ''), save_key()):
                return self.send(401, {'error': '合言葉が合わない'})
            with lock:
                now = datetime.datetime.now().timestamp()
                remote_saves[:] = [t for t in remote_saves if now - t < 3600]
                if len(remote_saves) >= REMOTE_PER_HOUR:
                    return self.send(429, {'error': '保存が続きすぎている。少し待ってから保存してください'})
                remote_saves.append(now)
        try:
            size = int(self.headers.get('Content-Length', '0'))
        except ValueError:
            size = -1
        if size <= 0 or size > MAX_BODY:
            return self.send(413, {'error': '大きすぎる'})
        try:
            body = json.loads(self.rfile.read(size).decode('utf-8'))
            if not isinstance(body, dict):
                raise ValueError
        except Exception:
            return self.send(400, {'error': 'JSON として読めない'})
        code, out = apply_save(body)
        self.send(code, out)


if __name__ == '__main__':
    MAPS.mkdir(parents=True, exist_ok=True)
    save_key()
    ThreadingHTTPServer(('0.0.0.0', PORT), Handler).serve_forever()
