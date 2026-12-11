# 星の置き場を、仕掛けを使う回数で選ぶための表を出す。
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/star_cost.py Assets/Maps/World2/2-15.txt [slow]
#
# 面の届く状態をすべて調べ、マスごとに「そのマスに触れてからゴールするまでに、スイッチやボタンを最少で何回切り替えるか」を出す。
# ゴールだけなら何回で済むかとの差が、そのマスに星を置いたときに増える切り替えの回数になる。
# 2026-12-11 に作者に「星がノーリスク」「星を取るなら2個目のスイッチを押して難しくしてほしい」と言われて作った。
# - 地図の数字は増える切り替えの回数（9 以上は 9）。. は届かない所。
# - 回数が同じなら秒数の短い道で比べる。下の一覧は（増える回数, 寄り道の秒数）の大きい順。
# - マップに星があれば、その星の回数と秒数も出す。
# 星の当たりは実機の 0.38 より小さい 0.25 で見る（star_spots.py と同じ）。
import heapq, io, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, stage, stagekit
from stage import P, World

R = 0.25


def table(text):
    """(ゴールの (回数, 秒), {マス: (回数, 秒)}, 状態の数) を返す。マスの値は、そのマスに触れてゴールするいちばん少ない（回数, 秒）"""
    text = text.replace('\r', '').strip('\n')
    rows = text.split('\n')
    H, W = len(rows), len(rows[0])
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
    try:
        start = search.settle(P(World(text)))
        sk = search.key(start)
        states = {sk}
        edges, wins = [], []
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
                n = sum(1 for e in q.log if e[0] in ('switch', 'button'))
                if q.won:
                    wins.append((pk, t, (n, q.t - p.t)))
                    continue
                qk = search.key(q)
                edges.append((pk, qk, t, (n, q.t - p.t)))
                if qk not in states:
                    states.add(qk)
                    queue.append(q)
    finally:
        stage.P.step = base

    def add(a, b):
        return (a[0] + b[0], a[1] + b[1])

    def fastest(src, adj):
        d = dict(src)
        h = [(v, k) for k, v in src.items()]
        heapq.heapify(h)
        while h:
            v, k = heapq.heappop(h)
            if v > d.get(k, (9e9, 9e9)):
                continue
            for nb, w in adj.get(k, ()):
                nv = add(v, w)
                if nv < d.get(nb, (9e9, 9e9)):
                    d[nb] = nv
                    heapq.heappush(h, (nv, nb))
        return d

    fw, bw = {}, {}
    for a, b, t, w in edges:
        fw.setdefault(a, []).append((b, w))
        bw.setdefault(b, []).append((a, w))
    from_start = fastest({sk: (0, 0.0)}, fw)
    goal_src = {}
    for pk, t, w in wins:
        goal_src[pk] = min(goal_src.get(pk, (9e9, 9e9)), w)
    to_goal = fastest(goal_src, bw)
    best = to_goal.get(sk)
    via = {}
    for a, b, t, w in edges:
        if a in from_start and b in to_goal:
            c = add(add(from_start[a], w), to_goal[b])
            for xy in t:
                via[xy] = min(via.get(xy, (9e9, 9e9)), c)
    for pk, t, w in wins:
        if pk in from_start:
            for xy in t:
                via[xy] = min(via.get(xy, (9e9, 9e9)), add(from_start[pk], w))
    return best, via, len(states)


def main(argv):
    if 'slow' in argv:
        search.SLOW_MOVES = True
    path = [a for a in argv if a != 'slow'][0]
    text = io.open(path, encoding='utf-8').read().replace('\r', '').strip('\n')
    rows = text.split('\n')
    H, W = len(rows), len(rows[0])
    stars = [(x, H - 1 - r) for r, line in enumerate(rows) for x, c in enumerate(line) if c == '*']
    bare = text.replace('*', ' ')
    best, via, n = table(bare)
    if best is None:
        sys.exit('%s: %d 状態まで調べてもゴールへ届かなかった' % (path, n))
    print('%s  states=%d  goal: %d switches, %.1fs' % (path, n, best[0], best[1]))
    for xy in stars:
        v = via.get(xy)
        print('  star %s: %s' % (xy, '+%d switches, +%.1fs' % (v[0] - best[0], v[1] - best[1]) if v else 'cannot take'))
    brows = bare.split('\n')
    spots = sorted(((via[xy][0] - best[0], via[xy][1] - best[1], xy) for xy in via if brows[H - 1 - xy[1]][xy[0]] == ' '),
                   reverse=True)
    print('  most switches: ' + '  '.join('%d,%d +%d/+%.1fs' % (xy[0], xy[1], k, s) for k, s, xy in spots[:12]))
    for r in range(H):
        y = H - 1 - r
        print(''.join(brows[r][x] if brows[r][x] != ' ' else
                      ('%d' % min(via[(x, y)][0] - best[0], 9) if (x, y) in via else '.') for x in range(W)))


if __name__ == '__main__':
    main(sys.argv[1:])
