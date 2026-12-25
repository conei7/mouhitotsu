# 同じ面の作り直しを、いくつかの AI に同じ依頼文で頼んで比べる。依頼文と流れは docs/design/作り直しを比べる.md にある。
# 使い方（プロジェクトのフォルダで）:
#   python tools/stage_check/contest.py try <節.py>...                  1つずつ確かめる。AI に渡す確かめもこれ
#   python tools/stage_check/contest.py check <回> <名前>=<フォルダ>...  AI ごとのフォルダの節を全部確かめ、Library/contest/<回> に写す
#   python tools/stage_check/contest.py place <回> [--world <番号>]     通った案を、名前を伏せて扉の無い面に並べ、家のサーバーへ送る
#                                                                      --world を付けると、案だけの別のワールドに分けて並べる（2026-12-21）
#   python tools/stage_check/contest.py reveal <回>                     批評の表の点を、どの AI の案かと並べて出す
#   python tools/stage_check/contest.py remove <回>                     並べた案を面の一覧から外し、家のサーバーへ送る
# place と remove は DRY=1 を付けると、何も書かずに並べ方だけを出す。
# 節.py のファイル名は作り直す面のファイル名（3-27.py など）。中身はワールドのスクリプトの節と同じ形で、
# ワールドのスクリプトの頭（確かめの関数）を読んだ後に動く。ほかの節の関数は使えない。
# 確かめるのは、節の確かめ（ALL OK）・feel.py・当たりを ±0.1 変えても同じ手順（sure_plan）・星の手順（star_sure）。
import io, json, os, random, shutil, subprocess, sys, tempfile
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
MAPS = os.path.join(ROOT, 'Assets', 'Maps')
LIB = os.path.join(ROOT, 'Library', 'contest')
SEP = '# ----------------------------------------------------------------'


def one(py, out):
    """節を1つ動かす（別のプロセスの中）。最後の行に結果の JSON を出す"""
    stage_file = os.path.splitext(os.path.basename(py))[0]
    world = os.path.join(HERE, 'world%s.py' % stage_file[0])
    prefix = io.open(world, encoding='utf-8').read().split(SEP)[0]
    sys.path.insert(0, HERE)
    sys.dont_write_bytecode = True
    sys.argv = [world, out]
    g = {'__file__': world, '__name__': '__main__'}
    exec(compile(prefix, world, 'exec'), g)
    # stars.py の星は今の面の座標なので、作り直した案には足さない。星は案のマップに書いたものだけ（2026-12-19 からは置かない）
    import stars
    stars.STARS.clear()
    exec(compile(io.open(py, encoding='utf-8-sig').read(), py, 'exec'), g)
    import stagekit
    allok = all(stagekit.results)
    path = os.path.join(out, stage_file + '.txt')
    res = {'stage': stage_file, 'allok': allok, 'map': os.path.exists(path)}
    if res['map']:
        import search, heapq
        import stage as sim
        from stage import World, P
        from star_route import star_sure
        text = search.load(path)
        src = io.open(os.path.join(HERE, 'world3.py'), encoding='utf-8').read()
        ns = dict(search=search, sim=sim, stagekit=stagekit, World=World, P=P, heapq=heapq)
        exec(src[src.index('SW0, BTN0 ='):src.index('def run_at(')].replace('def stage(', 'def _unused_stage('), ns)
        search.SLOW_MOVES = True
        res['sure'] = bool(ns['sure_plan'](text))
        if '*' in text:
            n = len(stagekit.results)
            star_sure(stage_file, text)
            res['star'] = bool(stagekit.results[n])
        else:
            res['star'] = None
        feel = subprocess.run([sys.executable, os.path.join(HERE, 'feel.py'), path], capture_output=True, text=True, encoding='utf-8')
        res['feel'] = (feel.stdout.strip().split('\n') or [''])[-1].split(None, 1)[-1]
    print('RESULT ' + json.dumps(res, ensure_ascii=False), flush=True)


def run_one(py, out):
    os.makedirs(out, exist_ok=True)
    env = dict(os.environ, PYTHONIOENCODING='utf-8')
    p = subprocess.run([sys.executable, os.path.abspath(__file__), '_one', py, out], capture_output=True, text=True,
                       encoding='utf-8', cwd=ROOT, env=env)
    log = p.stdout + p.stderr
    io.open(os.path.join(out, os.path.splitext(os.path.basename(py))[0] + '.log'), 'w', encoding='utf-8').write(log)
    for line in reversed(p.stdout.split('\n')):
        if line.startswith('RESULT '):
            return json.loads(line[7:]), log
    return {'stage': os.path.splitext(os.path.basename(py))[0], 'allok': False, 'map': False, 'error': (p.stderr.strip().split('\n') or [''])[-1]}, log


def passed(r):
    # 星の手順（star_sure）は実機より厳しい。今の 2-19 も NG だが、Editor では取れた。NG でも並べ、勝った案ならこちらで直す
    return r['allok'] and r['map'] and r.get('sure') and r.get('feel', '').endswith('ok')


def line(model, r):
    if 'error' in r:
        return '%-8s %-6s 動かない: %s' % (model, r['stage'], r['error'])
    star = '-' if r.get('star') is None else ('ok' if r.get('star') else 'NG')
    return '%-8s %-6s 確かめ %s  手順 %s  星 %s  %s  %s' % (model, r['stage'], 'ok' if r['allok'] else 'NG', 'ok' if r.get('sure') else 'NG',
                                                     star, r.get('feel', ''), '通った' if passed(r) else '落ちた')


def cmd_try(paths):
    for py in paths:
        out = tempfile.mkdtemp(prefix='contest-')
        r, log = run_one(os.path.abspath(py), out)
        print(log.rstrip()[-3000:] if not passed(r) else '')
        print(line('', r))
        print('マップ:', os.path.join(out, r['stage'] + '.txt'))


def cmd_check(rnd, pairs):
    base = os.path.join(LIB, rnd)
    jobs = []
    for pair in pairs:
        model, folder = pair.split('=', 1)
        for f in sorted(os.listdir(folder)):
            if f.endswith('.py') and f[0].isdigit() and '-' in f:
                dst = os.path.join(base, model)
                os.makedirs(dst, exist_ok=True)
                if os.path.abspath(os.path.join(folder, f)) != os.path.abspath(os.path.join(dst, f)):
                    shutil.copy(os.path.join(folder, f), os.path.join(dst, f))
                jobs.append((model, os.path.join(dst, f), dst))
    with ThreadPoolExecutor(max_workers=int(os.environ.get('JOBS', '4'))) as ex:
        results = list(ex.map(lambda j: (j[0], run_one(j[1], j[2])[0]), jobs))
    old = load(rnd, 'result.json') or {}
    for model, r in results:
        old.setdefault(model, {})[r['stage']] = r
        print(line(model, r), flush=True)
    save(rnd, 'result.json', old)


def load(rnd, name):
    p = os.path.join(LIB, rnd, name)
    return json.load(io.open(p, encoding='utf-8')) if os.path.exists(p) else None


def save(rnd, name, data):
    os.makedirs(os.path.join(LIB, rnd), exist_ok=True)
    io.open(os.path.join(LIB, rnd, name), 'w', encoding='utf-8').write(json.dumps(data, ensure_ascii=False, indent=1))


def server_catalog():
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'web'))
    import sbc_sync
    r = sbc_sync.remote()
    return sbc_sync, r['rev'], json.loads(r['files']['catalog.json'])


def send(sbc_sync, cat, maps):
    """面の一覧と、案のマップだけを家のサーバーへ送る。手元の catalog.json も同じにする。DRY=1 なら何も書かない"""
    text = json.dumps(cat, ensure_ascii=False, indent=4) + "\n"
    if os.environ.get('DRY'):
        print('DRY: 送らない。面の一覧 %d 面、マップ %d' % (sum(len(w['stages']) for w in cat['worlds']), len(maps)))
        return
    io.open(os.path.join(MAPS, 'catalog.json'), 'w', encoding='utf-8', newline='\n').write(text)
    files = [{'path': 'catalog.json', 'content': text}] + [{'path': n, 'content': sbc_sync.norm(t) + '\n'} for n, t in maps.items()]
    import urllib.request
    req = urllib.request.Request(sbc_sync.host() + '/api/save', data=json.dumps({'note': 'contest', 'files': files}).encode('utf-8'),
                                 headers={'Content-Type': 'application/json'})
    with urllib.request.urlopen(req, timeout=60) as res:
        out = json.loads(res.read().decode('utf-8'))
    sbc_sync.keep_rev(out['rev'])
    base = sbc_sync.load_base() or {}
    for f in files:
        base[f['path']] = sbc_sync.mark(f['content'])
    io.open(sbc_sync.BASE, 'w', encoding='utf-8').write(json.dumps(base, ensure_ascii=False, indent=1))
    print('家のサーバーへ送った: %d ファイル、版 %d' % (len(files), out['rev']))


def cmd_place(rnd, world=None):
    result = load(rnd, 'result.json')
    if not result:
        sys.exit('先に check をする')
    if load(rnd, 'key.json'):
        sys.exit('もう並べてある。先に remove する')
    sbc_sync, rev, cat = server_catalog()
    shown = {s['file']: s['name'] for w in cat['worlds'] for s in w['stages']}
    by_stage = {}
    for model, stages in result.items():
        for stage_file, r in stages.items():
            # 今の面をそのまま残した案は並べない。比べても元の面と同じになる
            mine = os.path.join(LIB, rnd, model, stage_file + '.txt')
            now = os.path.join(MAPS, 'World%s' % stage_file[0], stage_file + '.txt')
            if passed(r) and os.path.exists(now) and io.open(mine, encoding='utf-8').read().replace('\r', '').strip() == \
                    io.open(now, encoding='utf-8').read().replace('\r', '').strip():
                print('%s  %s は今の面のまま。並べない' % (model, stage_file))
                continue
            if passed(r):
                by_stage.setdefault(stage_file, []).append(model)
    key, maps = {}, {}
    rng = random.Random()
    # 作り直す前の面の遊ぶ順の名前。一度並べて外した回は、そのときの名前を使う。
    # 外した後に今の面を別のファイルに入れ替えると、一覧から引けなくなるため（2026-12-21）
    first = {v['stage']: v['original'] for v in (load(rnd, 'key-first.json') or {}).values()}

    def original_of(stage_file):
        return first.get(stage_file) or shown.get('World%s/%s.txt' % (stage_file[0], stage_file), stage_file)

    def play_order(stage_file):
        # ファイルの番号ではなく、今の面の遊ぶ順に並べる（3-27 は遊ぶ順で 3-3 など）
        return [int(x) for x in original_of(stage_file).split('-')]
    for stage_file in sorted(by_stage, key=play_order):
        models = by_stage[stage_file]
        rng.shuffle(models)
        # 作者は案を今のワールドに混ぜたくない。--world のときは案だけのワールドに並べる（2026-12-21）
        wn = world or int(stage_file[0])
        while len(cat['worlds']) < wn:
            cat['worlds'].append({'name': 'ワールド%d' % (len(cat['worlds']) + 1), 'hub': '', 'hubMap': '', 'stages': []})
        w = cat['worlds'][wn - 1]
        original = original_of(stage_file)
        for i, model in enumerate(models):
            letter = 'ABCDEFGH'[i]
            rel = 'Contest/%s/%s-%s.txt' % (rnd, stage_file, letter)
            text = io.open(os.path.join(LIB, rnd, model, stage_file + '.txt'), encoding='utf-8').read()
            if not os.environ.get('DRY'):
                os.makedirs(os.path.dirname(os.path.join(MAPS, rel)), exist_ok=True)
                # 終わりに改行を付けない。付けるとゲームが空の行を1行足し、面が1マス上にずれる（2026-12-21）
                io.open(os.path.join(MAPS, rel), 'w', encoding='utf-8', newline='\n').write(text.replace('\r', '').rstrip('\n'))
            maps[rel] = text
            sid = 'cx_%s_%s_%s' % (rnd.replace('-', ''), stage_file.replace('-', '_'), letter)
            name = '%d-%d' % (wn, len(w['stages']) + 1)
            w['stages'].append({'id': sid, 'name': name, 'file': rel, 'map': '', 'hint': '', 'hintAfterSwitch': False,
                                'hintUntilOverview': False, 'theme': '%s の作り直し 案%s' % (original, letter), 'edited': False})
            key[sid] = {'model': model, 'stage': stage_file, 'original': original, 'name': name, 'letter': letter}
            print('%s  %s の案%s' % (name, original, letter))
    if not os.environ.get('DRY'):
        save(rnd, 'key.json', key)
        if not load(rnd, 'key-first.json'):
            save(rnd, 'key-first.json', key)
    send(sbc_sync, cat, maps)
    print('Editor の「Mouhitotsu/面の一覧を JSON から取り込む」を実行する。作者はエディタの「遊ぶ」か批評の表から遊ぶ')


def cmd_reveal(rnd):
    key = load(rnd, 'key.json')
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'web'))
    import review_sheet
    _, stages = review_sheet.fetch()
    total = {}
    for sid, k in sorted(key.items(), key=lambda kv: (kv[1]['stage'], kv[1]['letter'])):
        e = stages.get(sid, {})
        cols = review_sheet.columns(e)
        print('%-6s 案%s %-8s %-4s %-4s %-6s %s' % (k['original'], k['letter'], k['model'], cols[0] or '-', cols[1] or '-', cols[2] or '-', cols[4]))
        score = {'bad': 1, 'fix': 2, 'ok': 3, 'good': 4}.get(e.get('overall'))
        if score:
            total.setdefault(k['model'], []).append(score)
    for model, s in sorted(total.items(), key=lambda kv: -sum(kv[1]) / len(kv[1])):
        print('%-8s 平均 %.2f（%d 面）' % (model, sum(s) / len(s), len(s)))


def cmd_remove(rnd):
    key = load(rnd, 'key.json') or {}
    sbc_sync, rev, cat = server_catalog()
    for w in cat['worlds']:
        w['stages'] = [s for s in w['stages'] if s['id'] not in key]
    # 案だけのワールドが空になったら、後ろから外す
    while cat['worlds'] and not cat['worlds'][-1]['stages'] and not cat['worlds'][-1].get('hub'):
        cat['worlds'].pop()
    send(sbc_sync, cat, {})
    os.replace(os.path.join(LIB, rnd, 'key.json'), os.path.join(LIB, rnd, 'key-removed.json'))
    print('面の一覧から外した。マップは Assets/Maps/Contest/%s に残した。Editor でもう一度取り込む' % rnd)


if __name__ == '__main__':
    a = sys.argv[1:]
    if not a:
        print(__doc__ or open(__file__, encoding='utf-8').read().split('\nimport')[0])
    elif a[0] == '_one':
        one(a[1], a[2])
    elif a[0] == 'try':
        cmd_try(a[1:])
    elif a[0] == 'check':
        cmd_check(a[1], a[2:])
    elif a[0] == 'place':
        cmd_place(a[1], int(a[a.index('--world') + 1]) if '--world' in a else None)
    elif a[0] == 'reveal':
        cmd_reveal(a[1])
    elif a[0] == 'remove':
        cmd_remove(a[1])
