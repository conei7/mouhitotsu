# 家のサーバーにあるマップと、このリポジトリの Assets/Maps を合わせる。
#   python tools/web/sbc_sync.py status   サーバーとの違いを見る
#   python tools/web/sbc_sync.py pull     サーバーの内容を Assets/Maps へ写す（作者が直した面を取り込む）
#   python tools/web/sbc_sync.py push     Assets/Maps の内容をサーバーへ送る（こちらで直した面を渡す）
# サーバーの場所は tools/web/sbc_host.txt に1行で書く（例 http://192.168.0.10:8802）。Git には入れない。
# push の前に pull する。pull していない保存がサーバーにあると、push は止まる。
import io, json, os, sys, urllib.request

MAPS = 'Assets/Maps/'
REV = 'Library/sbc_sync_rev.txt'


def host():
    h = os.environ.get('GPP_SBC', '')
    if not h and os.path.exists('tools/web/sbc_host.txt'):
        h = io.open('tools/web/sbc_host.txt', encoding='utf-8').read().strip()
    if not h:
        sys.exit('サーバーの場所が分からない。tools/web/sbc_host.txt に書く')
    return h.rstrip('/')


def norm(t):
    return t.replace('\r', '').rstrip('\n')


def remote():
    with urllib.request.urlopen(host() + '/api/maps', timeout=30) as r:
        return json.loads(r.read().decode('utf-8'))


def local():
    """いまの一覧が使っているファイル。以前のステージ（Assets/Maps 直下）は入れない。"""
    out = {}
    cat = json.load(io.open(MAPS + 'catalog.json', encoding='utf-8'))
    names = ['catalog.json']
    for w in cat['worlds']:
        if w.get('hub'):
            names.append(w['hub'])
        names += [s['file'] for s in w['stages']]
    for n in names:
        out[n] = io.open(MAPS + n, encoding='utf-8', newline='').read()
    return out


def diff(a, b):
    """a にあって b と違うもの、a に無くて b にあるもの。"""
    changed = sorted(n for n in a if n not in b or norm(a[n]) != norm(b[n]))
    gone = sorted(n for n in b if n not in a)
    return changed, gone


def saved_rev():
    return int(io.open(REV).read().strip()) if os.path.exists(REV) else -1


def keep_rev(rev):
    os.makedirs(os.path.dirname(REV), exist_ok=True)
    io.open(REV, 'w').write(str(rev))


def main():
    cmd = sys.argv[1] if len(sys.argv) > 1 else 'status'
    r, mine = remote(), local()
    theirs = r['files']
    if cmd == 'status':
        changed, gone = diff(theirs, mine)
        print('サーバーの版 %d（前に合わせた版 %d）' % (r['rev'], saved_rev()))
        print('サーバーと違う: ' + (' '.join(changed) or 'なし'))
        print('サーバーに無い: ' + (' '.join(gone) or 'なし'))
    elif cmd == 'pull':
        if not theirs.get('catalog.json'):
            sys.exit('サーバーが空。先に push する')
        changed, gone = diff(theirs, mine)
        for n in changed:
            os.makedirs(os.path.dirname(MAPS + n), exist_ok=True)
            # マップは終わりに改行を付けない（stagekit の書き方と同じ）。一覧は付ける
            io.open(MAPS + n, 'w', encoding='utf-8', newline='\n').write(norm(theirs[n]) + ('\n' if n.endswith('.json') else ''))
        for n in gone:
            for p in (MAPS + n, MAPS + n + '.meta'):
                if os.path.exists(p):
                    os.remove(p)
        keep_rev(r['rev'])
        print('取り込んだ: ' + (' '.join(changed) or 'なし'))
        print('消した: ' + (' '.join(gone) or 'なし'))
    elif cmd == 'push':
        if r['rev'] != saved_rev() and r['rev'] != 0 and '--force' not in sys.argv:
            sys.exit('サーバーに取り込んでいない保存がある（版 %d）。先に pull する' % r['rev'])
        changed, gone = diff(mine, theirs)
        files = [{'path': n, 'content': norm(mine[n]) + '\n'} for n in changed] + [{'path': n, 'content': None} for n in gone]
        if not files:
            keep_rev(r['rev'])
            print('送るものはない')
            return
        req = urllib.request.Request(host() + '/api/save', data=json.dumps({'note': 'repo', 'files': files}).encode('utf-8'),
                                     headers={'Content-Type': 'application/json'})
        with urllib.request.urlopen(req, timeout=60) as res:
            out = json.loads(res.read().decode('utf-8'))
        keep_rev(out['rev'])
        print('送った: %d 件（版 %d）' % (len(files), out['rev']))
    else:
        sys.exit('status / pull / push のどれかを渡す')


if __name__ == '__main__':
    main()
