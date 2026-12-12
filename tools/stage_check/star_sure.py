# 星を取ってゴールする手順を、当たりを ±0.1 変えても同じになる形（world3.py の sure_plan）で探し、replay.cs が読む形で書く。
# star_replay.py の手順は、跳びながら宙のスイッチに触れて弧を変えることがあり、実機でずれる（2026-12-12 の 4-7）。
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/star_sure.py <書き出すファイル> <マップ.txt>...
# 面の名前は遊ぶ順の名前になる。ゴールは計算の当たりより深く（GOALD、ふだんは0.8）重なったときに着いたと見る。
import io, os, sys, heapq, json
sys.path.insert(0, 'tools/stage_check')
import search, stage as sim, stagekit
search.SLOW_MOVES = True
from stage import World, P
src = io.open('tools/stage_check/world3.py', encoding='utf-8').read()
ns = dict(search=search, sim=sim, stagekit=stagekit, World=World, P=P, heapq=heapq)
exec(src[src.index('SW0, BTN0 ='):src.index('def run_at(')].replace('def stage(', 'def _unused_stage('), ns)
R, GOALD = 0.25, float(os.environ.get('GOALD', '0.8'))
cat = json.load(io.open('Assets/Maps/catalog.json', encoding='utf-8'))
shown = {st['file'].split('/')[-1][:-4]: st['name'] for w in cat['worlds'] for st in w['stages']}
code = {'walk': 'w', 'jump': 'j', 'jumpwalk': 'jw', 'diag': 'd', 'swalk': 'sw', 'sjump': 'sjw'}
lines = []
for f in sys.argv[2:]:
    name = os.path.splitext(os.path.basename(f))[0]
    text = search.load(f)
    rows = text.split('\n'); H = len(rows)
    stars = frozenset((x, H - 1 - r) for r, l in enumerate(rows) for x, c in enumerate(l) if c == '*')
    base_step, base_key = sim.P.step, search.key

    def step(s, stars=stars):
        base_step(s)
        got = getattr(s, 'got', frozenset())
        now = frozenset(c for c in stars if c not in got and stagekit.star_hit(s.pos, c, R))
        if now:
            s.got = got | now
        if s.won and not (abs(s.pos[0] - s.w.goal[0]) < GOALD and abs(s.pos[1] - s.w.goal[1]) < GOALD):
            s.won = False
        if s.won and getattr(s, 'got', frozenset()) != stars:
            s.won = False; s.dead = True
    sim.P.step = step
    search.key = lambda p: base_key(p) + (getattr(p, 'got', frozenset()),)
    try:
        plan = ns['sure_plan'](text, limit=int(os.environ.get('LIMIT', '200000')))
        print(shown.get(name, name), 'plan' if plan else 'NONE', flush=True)
        if plan:
            p = search.settle(P(World(text))); st = []
            for kind, v in plan:
                q = search.apply(p, (kind, v))
                st.append('%s,%d,%.3f,%.3f,%.3f,%.3f,%.2f,%.3f' % (code[kind], v, p.pos[0], p.pos[1], q.pos[0], q.pos[1], getattr(q, 'waited', 0.0), p.t))
                p = q
            lines.append(shown.get(name, name) + ';' + ';'.join(st))
    finally:
        sim.P.step, search.key = base_step, base_key
io.open(sys.argv[1], 'w', newline='\n').write('\n'.join(lines) + '\n')
