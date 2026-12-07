# 星（*）の置き場を選ぶための表を出す。
# 使い方: python tools/stage_check/star_spots.py Assets/Maps/World2/2-12.txt [slow]
#
# 面の届く状態をすべて調べ、マスごとに「そのマスに触れてからゴールする、いちばん速い秒数」を出す。
# 星を取らないいちばん速い秒数との差が、そのマスに星を置いたときの寄り道の長さになる。
# - 地図の数字は寄り道の秒数（9 以上は 9）。0 は、いちばん速い手順のどれかがそのマスを通るという意味。. は届かない所。
# - 星の当たりは実機の 0.38 より小さい 0.25 で見る。ぎりぎりかすめるだけのマスは、実機で取れないことがある。
# - マップに星があれば、その星の寄り道の秒数も出す。
# 星の決め方は docs/decisions/2026-12-07-星をこちらで置く.md。slow を付けると、ゆっくり歩く手も試す（1-4 より後ろ）。
import heapq, io, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, stage, stagekit
from stage import P, World

R = 0.25
path = sys.argv[1]
if 'slow' in sys.argv[2:]:
    search.SLOW_MOVES = True
text = io.open(path, encoding='utf-8').read().replace('\r', '').strip('\n')
rows = text.split('\n')
H, W = len(rows), len(rows[0])
stars = [(x, H - 1 - r) for r, line in enumerate(rows) for x, c in enumerate(line) if c == '*']
text = text.replace('*', ' ')
rows = text.split('\n')


def cell(x, y):
    return rows[H - 1 - y][x]


touch = set()
base = stage.P.step


def step(s):
    base(s)
    x, y = s.pos
    for cx in range(int(math.floor(x)) - 1, int(math.floor(x)) + 3):
        for cy in range(int(math.floor(y)) - 1, int(math.floor(y)) + 3):
            if 0 < cx < W and 0 < cy < H and stagekit.star_hit(s.pos, (cx, cy), R):
                touch.add((cx, cy))


stage.P.step = step
start = search.settle(P(World(text)))
sk = search.key(start)
states = {sk}
edges, wins = [], []      # (前, 後, 触れたマス, 秒数)
queue, head = [start], 0
while head < len(queue) and len(states) < search.NODE_LIMIT:
    p = queue[head]; head += 1
    pk = search.key(p)
    for act in search.actions(p):
        touch.clear()
        q = search.apply(p, act)
        if q is None:
            continue
        t = frozenset(touch)
        if q.won:
            wins.append((pk, t, q.t - p.t))
            continue
        qk = search.key(q)
        edges.append((pk, qk, t, q.t - p.t))
        if qk not in states:
            states.add(qk)
            queue.append(q)
stage.P.step = base


def fastest(src, adj):
    d = dict(src)
    h = [(v, k) for k, v in src.items()]
    heapq.heapify(h)
    while h:
        v, k = heapq.heappop(h)
        if v > d.get(k, 1e9):
            continue
        for n, w in adj.get(k, ()):
            if v + w < d.get(n, 1e9):
                d[n] = v + w
                heapq.heappush(h, (v + w, n))
    return d


fw, bw = {}, {}
for a, b, t, w in edges:
    fw.setdefault(a, []).append((b, w))
    bw.setdefault(b, []).append((a, w))
from_start = fastest({sk: 0.0}, fw)
goal_src = {}
for pk, t, w in wins:
    goal_src[pk] = min(goal_src.get(pk, 1e9), w)
to_goal = fastest(goal_src, bw)
if sk not in to_goal:
    sys.exit('%s: %d 状態まで調べてもゴールへ届かなかった。slow を付けるか、search.NODE_LIMIT を上げて試す' % (path, len(states)))
best = to_goal[sk]
via = {}
for a, b, t, w in edges:
    if a in from_start and b in to_goal:
        c = from_start[a] + w + to_goal[b]
        for xy in t:
            via[xy] = min(via.get(xy, 1e9), c)
for pk, t, w in wins:
    if pk in from_start:
        for xy in t:
            via[xy] = min(via.get(xy, 1e9), from_start[pk] + w)

print('%s  states=%d  fastest=%.1fs' % (path, len(states), best))
for xy in stars:
    print('  star %s: %s' % (xy, ('+%.1fs' % (via[xy] - best)) if xy in via else 'cannot take (radius %.2f)' % R))
spots = sorted(((via[xy] - best, xy) for xy in via if cell(*xy) == ' '), reverse=True)
print('  longest detours: ' + '  '.join('%d,%d +%.1fs' % (xy[0], xy[1], d) for d, xy in spots[:10]))
for r in range(H):
    y = H - 1 - r
    print(''.join(rows[r][x] if rows[r][x] != ' ' else
                  ('%d' % min(int(via[(x, y)] - best), 9) if (x, y) in via else '.') for x in range(W)))
