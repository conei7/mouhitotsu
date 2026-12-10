# マップ部屋の初めの場所から、扉ごとに立つまでの手順を書き出す。Editor では editor/replay.cs で再生する。
# 書き出す形は replay.py と同じ。扉の番号は hub_doors.py と同じく、下の扉から数える。
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/hub_route.py <hub.txt> <ワールドの番号> <書き出す先> <扉の番号...>
# 通しで確かめるときは tools/stage_check/hub_replay.sh を使う。
# ふつうの探しで道が無い扉は、WIDE=1 を付けて広く探す（時間がかかる）。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, stage
from stage import World, P
search.SLOW_MOVES = True
path, name, outdir = sys.argv[1:4]
name = 'ワールド%s' % name if name.isdigit() else name
lines = search.load(path).split('\n'); h = len(lines)
doors = sorted(((h - 1 - r, x) for r, l in enumerate(lines) for x, c in enumerate(l) if c == 'D'))
def variant(goal):
    return '\n'.join(''.join(('G' if (h - 1 - r, x) == goal else ' ') if c in 'DNP' else c for x, c in enumerate(l)) for r, l in enumerate(lines))
# 扉は空中でかすめても入れない。立って扉の当たり（0.7x0.9、プレイヤー0.8）の中にいるときだけ着いたと見る。少し余裕を取る
base_step = stage.P.step
def step(q):
    base_step(q)
    if q.won:
        g = q.w.goal
        if not (q.gr and abs(q.pos[0] - g[0]) < 0.70 and abs(q.pos[1] - g[1]) < 0.80): q.won = False
stage.P.step = step
for n in map(int, sys.argv[4:]):
    text = variant(doors[n - 1]); sol = None
    for half in (0.55, 0.5, 0.45, 0.3):
        stage.SPIKE_HALF = half
        sol = search.plain(text) if not os.environ.get('WIDE') else search.search(text)[0]
        if sol: break
    stage.SPIKE_HALF = 0.3
    if not sol: print('door', n, 'NO ROUTE'); continue
    p = search.settle(P(World(text))); st = []
    for kind, v in sol:
        q = search.apply(p, (kind, v))
        code = {'walk': 'w', 'jump': 'j', 'jumpwalk': 'jw', 'diag': 'd', 'swalk': 'sw', 'sjump': 'sjw'}[kind]
        st.append('%s,%d,%.3f,%.3f,%.3f,%.3f,%.2f,%.3f' % (code, v, p.pos[0], p.pos[1], q.pos[0], q.pos[1], getattr(q, 'waited', 0.0), p.t))
        p = q
    io.open(os.path.join(outdir, 'hub_%d.txt' % n), 'w', encoding='utf-8', newline='\n').write(name + ';' + ';'.join(st) + '\n')
    print('door', n, 'at', doors[n - 1][::-1], 'spikes', half, len(sol), 'steps, ends', tuple(round(c, 2) for c in p.pos))
