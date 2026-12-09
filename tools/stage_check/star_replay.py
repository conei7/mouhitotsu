# 星を取ってゴールする手順を、Editor の自動操作（editor/replay.cs）が読む形で書き出す。
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/star_replay.py Library/stage_check/replay.txt Assets/Maps/World2/2-6.txt ...
# 手順は search.plain で探す。歩けば済む所は歩き、足場のふちに降りる跳びを避ける。search.search の手順は Editor でずれやすい。
# トゲを太らせて探す。太らせる大きさは環境変数 HALVES（大きい順。ふだんは 0.55,0.5,0.45,0.3）。0.3 でしか見つからない星は、実機で取れないことがある。
import io, os, sys
sys.path.insert(0, 'tools/stage_check')
import search, stage, stagekit
from stage import World, P
search.SLOW_MOVES = True
# スイッチとボタンを太らせて探すこともできる（SWH・BTNH）。実機の当たりは計算より0.02広く、避けて跳ぶ手がかすると変わる。
# 避けて跳ぶボタンのある面は BTNH=0.5 で探すと、Editor で通る（4-15 がそうだった）。
stage.SW_BOX_HALF = float(os.environ.get('SWH', stage.SW_BOX_HALF))
stage.BTN_HALF = float(os.environ.get('BTNH', stage.BTN_HALF))
R = float(os.environ.get('STAR_R', '0.25'))
# ゴールは、計算の当たり（0.9）より GOALD だけ深く重なったときに着いたと見る。0.9 ちょうどでかすめる手は、実機で届かない（2-14）
GOALD = float(os.environ.get('GOALD', '0.8'))
# CORNERDEAD=1 は、無重力で壁と床の隅に立つ手を使わない。隅から跳ぶと、実機は壁から、計算は床から跳ぶ（5-6）
CORNERDEAD = bool(os.environ.get('CORNERDEAD'))
def route(text, stars):
    base_step, base_key = stage.P.step, search.key
    def step(s):
        base_step(s)
        got = getattr(s, 'got', frozenset())
        now = frozenset(c for c in stars if c not in got and stagekit.star_hit(s.pos, c, R))
        if now: s.got = got | now
        if CORNERDEAD and s.gr and s.gravity() == (0.0, 0.0) and not s.won:
            if (s.sup(s.pos, (1, 0)) or s.sup(s.pos, (-1, 0))) and (s.sup(s.pos, (0, 1)) or s.sup(s.pos, (0, -1))):
                s.dead = True
        if s.won and not (abs(s.pos[0] - s.w.goal[0]) < GOALD and abs(s.pos[1] - s.w.goal[1]) < GOALD): s.won = False
        if s.won and getattr(s, 'got', frozenset()) != stars: s.won = False; s.dead = True
    stage.P.step = step
    search.key = lambda p: base_key(p) + (getattr(p, 'got', frozenset()),)
    try:
        for half in tuple(float(x) for x in os.environ.get("HALVES","0.55,0.5,0.45,0.3").split(",")):  # 実のトゲは 0.3
            stage.SPIKE_HALF = half
            sol = search.plain(text)
            if sol: return sol, half
        return None, None
    finally:
        stage.P.step, search.key = base_step, base_key
        stage.SPIKE_HALF = 0.3
import json
cat = {st['file']: st['name'] for w in json.load(io.open('Assets/Maps/catalog.json', encoding='utf-8'))['worlds'] for st in w['stages']}
lines = []
for path in sys.argv[2:]:
    text = io.open(path, encoding='utf-8').read().replace('\r', '').strip('\n')
    rows = text.split('\n')
    stars = frozenset((x, len(rows) - 1 - r) for r, l in enumerate(rows) for x, c in enumerate(l) if c == '*')
    sol, half = route(text, stars)
    name = cat[path.replace(chr(92), '/').split('Assets/Maps/')[1]]
    if not sol:
        print(name, 'NO ROUTE'); continue
    p = search.settle(P(World(text)))
    st = []
    for kind, v in sol:
        q = search.apply(p, (kind, v))
        code = {'walk': 'w', 'jump': 'j', 'jumpwalk': 'jw', 'diag': 'd', 'swalk': 'sw', 'sjump': 'sjw'}[kind]
        # 8つめはその手を始めた計算上の秒。replay.cs はこれより先に進まない
        st.append('%s,%d,%.3f,%.3f,%.3f,%.3f,%.2f,%.3f' % (code, v, p.pos[0], p.pos[1], q.pos[0], q.pos[1], getattr(q, 'waited', 0.0), p.t))
        p = q
    lines.append(name + ';' + ';'.join(st))
    print(name, 'spikes', half, len(sol), 'steps')
io.open(sys.argv[1], 'w', newline='\n').write('\n'.join(lines) + '\n')
