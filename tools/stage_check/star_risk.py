# 星にリスクがあるかを数える。
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/star_risk.py Assets/Maps/World2/2-13.txt ... [slow]
#
# 面の届く状態をすべて調べ、トゲに当たる手が1つでもある状態を「危ない所」と見る。
# S からゴールまで、どう進んでも通る危ない所の数（いちばん少ない数）を出す。星を取ってからゴールする道でも同じ数を出す。
# 星の数がゴールの数より多いほど、星を取るときに失敗しうる所が多い。2026-12-11 に作者に「星がノーリスク」と言われて作った。
# 決め方は docs/decisions/2026-12-11-ワールド2の作り直し.md。
import heapq, io, math, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, stage, stagekit
from stage import P, World

R = 0.25


def risk(text, limit=None):
    """(ゴールまでの危ない所, {星: 星を取ってゴールまでの危ない所}, 星を取る道の秒数の差 {星: 秒}, 状態の数) を返す。
    取れない星は None"""
    text = text.replace('\r', '').strip('\n')
    rows = text.split('\n')
    H, W = len(rows), len(rows[0])
    stars = [(x, H - 1 - r) for r, line in enumerate(rows) for x, c in enumerate(line) if c == '*']
    text = text.replace('*', ' ')
    touch = set()
    base = stage.P.step

    def step(s):
        base(s)
        for c in stars:
            if stagekit.star_hit(s.pos, c, R):
                touch.add(c)
    stage.P.step = step
    try:
        start = search.settle(P(World(text)))
        sk = search.key(start)
        seen = {sk}
        danger = {}
        edges, wins = [], []
        queue, head = [start], 0
        while head < len(queue) and len(seen) < (limit or search.NODE_LIMIT):
            p = queue[head]; head += 1
            pk = search.key(p)
            hit = False
            for act in search.actions(p):
                touch.clear()
                q = search.apply(p, act)
                if q is None:
                    hit = True
                    continue
                t = frozenset(touch)
                if q.won:
                    wins.append((pk, t, q.t - p.t))
                    continue
                qk = search.key(q)
                edges.append((pk, qk, t, q.t - p.t))
                if qk not in seen:
                    seen.add(qk)
                    queue.append(q)
            danger[pk] = hit
    finally:
        stage.P.step = base

    # 状態は (場所, 取った星) の組で数える。重みは (危ない所の数, 秒)
    def run(want):
        best = {}
        s0 = (sk, frozenset())
        h = [((0, 0.0), s0)]
        best[s0] = (0, 0.0)
        result = None
        adj = {}
        for a, b, t, w in edges:
            adj.setdefault(a, []).append((b, t, w))
        win = {}
        for a, t, w in wins:
            win.setdefault(a, []).append((t, w))
        while h:
            (d, sec), (k, got) = heapq.heappop(h)
            if best.get((k, got), (9e9, 9e9)) < (d, sec):
                continue
            here = d + (1 if danger.get(k) else 0)
            for t, w in win.get(k, ()):
                g2 = got | (t & want)
                if want <= g2 and (result is None or (here, sec + w) < result):
                    result = (here, sec + w)
            for b, t, w in adj.get(k, ()):
                g2 = got | (t & want)
                v = (here, sec + w)
                if v < best.get((b, g2), (9e9, 9e9)):
                    best[(b, g2)] = v
                    heapq.heappush(h, (v, (b, g2)))
        return result

    goal = run(frozenset())
    per, extra = {}, {}
    for c in stars:
        r = run(frozenset([c]))
        per[c] = r[0] if r else None
        extra[c] = (r[1] - goal[1]) if (r and goal) else None
    return (goal[0] if goal else None), per, extra, len(seen)


def main(argv):
    if 'slow' in argv:
        search.SLOW_MOVES = True
    for path in [a for a in argv if a != 'slow']:
        text = io.open(path, encoding='utf-8').read()
        g, per, extra, n = risk(text)
        stars = '  '.join('star %s: %s (+%.1fs)' % (c, per[c], extra[c]) if per[c] is not None else 'star %s: cannot take' % (c,)
                          for c in per) or 'no star'
        print('%-34s goal %s  %s  states=%d' % (os.path.basename(path), g, stars, n))


if __name__ == '__main__':
    main(sys.argv[1:])
