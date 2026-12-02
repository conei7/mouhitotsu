# catalog.json にある面を全部読み、解けることと詰む状態が無いことを確かめる。
# ブラウザのエディタで直した面は、ワールドごとのスクリプトを通らない。直した後はこれで確かめる。
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/check_catalog.py [ワールドの名前に含まれる字] [--all]
#   何も付けなければ、エディタで直した面（edited）だけを見る。--all で全部を見る。
import io, json, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search
stage.SPIKE_HALF = 0.3
search.SLOW_MOVES = True

STAR_R = 0.38     # 星の当たりの半径（Assets/Resources/StarPickup.prefab と同じ）


def star_notes(text):
    """取らなくてもよい星（*）を全部取ってからゴールできるかを見る。ゲームと同じく、やられずに1回で通すこと。
    探す間だけ、星に触れたことを状態に持たせ、全部に触れるまでゴールを数えない"""
    rows = text.split('\n')
    stars = frozenset((x, len(rows) - 1 - r) for r, line in enumerate(rows) for x, c in enumerate(line) if c == '*')
    base_step, base_key = stage.P.step, search.key

    def step(s):
        base_step(s)
        got = getattr(s, 'got', frozenset())
        now = frozenset(c for c in stars if c not in got and abs(s.pos[0] - c[0]) < stage.HALF + STAR_R and abs(s.pos[1] - c[1]) < stage.HALF + STAR_R)
        if now:
            s.got = got | now
        if s.won and getattr(s, 'got', frozenset()) != stars:
            s.won = False
    stage.P.step = step
    search.key = lambda p: base_key(p) + (getattr(p, 'got', frozenset()),)
    try:
        sol = search.search(text)[0]
    finally:
        stage.P.step, search.key = base_step, base_key
    ok = sol is not None
    return ok, ['%d star%s %s' % (len(stars), '' if len(stars) == 1 else 's', 'ok' if ok else 'NG (cannot take all and reach the goal)')]


root = 'Assets/Maps/'
data = json.load(io.open(root + 'catalog.json', encoding='utf-8'))
want = [a for a in sys.argv[1:] if not a.startswith('--')]
everything = '--all' in sys.argv
bad = 0
seen = 0
for w in data['worlds']:
    if want and not any(k in w['name'] for k in want):
        continue
    for st in w['stages']:
        if not everything and not st.get('edited'):
            continue
        seen += 1
        text = io.open(root + st['file'], encoding='utf-8').read().replace('\r', '').strip('\n')
        rows = text.split('\n')
        ragged = len(set(len(r) for r in rows)) != 1
        sol, nodes, status = search.search(text)
        total, dead, _ = search.dead_ends(text) if sol else (0, 0, None)
        stars_ok, stars = star_notes(text) if '*' in text and not ragged else (True, [])
        ok = sol is not None and not ragged and stars_ok
        bad += 0 if ok else 1
        print('%-6s %-28s %dx%d  %s  dead ends=%d%s%s  %s' % (st['name'], st['file'], len(rows[0]), len(rows),
              'SOLVED' if sol else 'NOT FOUND (%s)' % status, dead, '  RAGGED ROWS' if ragged else '',
              ('  ' + ', '.join(stars)) if stars else '', 'ok' if ok else 'NG'))
print()
print('%d stages checked, %d NG' % (seen, bad))
