# 当たりを ±0.1 変えても同じになる手順（world3.py の sure_plan）を探し、Editor の replay.cs が読む形で書く。
# 面の名前は遊ぶ順の名前（catalog.json の name）にする。Editor ではその名前で面を探すため。
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/sure_replay.py <書き出すファイル> <マップ.txt>...
# 探す状態の数は LIMIT で変える（ふだんは60000）。見つからない面は、跳びながら宙のスイッチに触れないと解けない形の疑いがある。
import sys, os, io, heapq
sys.path.insert(0, 'tools/stage_check')
import search, stage as sim, stagekit
search.SLOW_MOVES = True
from stage import World, P
src = io.open('tools/stage_check/world3.py', encoding='utf-8').read()
a = src.index('SW0, BTN0 =')
b = src.index('def run_at(')
ns = dict(search=search, sim=sim, stagekit=stagekit, World=World, P=P, heapq=heapq)
exec(src[a:b].replace('def stage(', 'def _unused_stage('), ns)
import json
cat = json.load(io.open('Assets/Maps/catalog.json', encoding='utf-8'))
shown = {st['file'].split('/')[-1][:-4]: st['name'] for w in cat['worlds'] for st in w['stages']}
lines = []
for f in sys.argv[2:]:
    name = os.path.splitext(os.path.basename(f))[0]
    text = search.load(f)
    plan = ns['sure_plan'](text, limit=int(os.environ.get('LIMIT', '60000')))
    print(name, 'plan' if plan else 'NONE', flush=True)
    if not plan:
        continue
    p = search.settle(P(World(text)))
    steps = []
    for kind, v in plan:
        q = search.apply(p, (kind, v))
        code = {'walk': 'w', 'jump': 'j', 'jumpwalk': 'jw', 'diag': 'd', 'swalk': 'sw', 'sjump': 'sjw'}[kind]
        steps.append('%s,%d,%.3f,%.3f,%.3f,%.3f,%.2f,%.3f' % (code, v, p.pos[0], p.pos[1], q.pos[0], q.pos[1], getattr(q, 'waited', 0.0), p.t))
        p = q
    print('  won' if p.won else '  NOT WON')
    lines.append(shown.get(name, name) + ';' + ';'.join(steps))
io.open(sys.argv[1], 'w', newline='\n').write('\n'.join(lines) + '\n')
