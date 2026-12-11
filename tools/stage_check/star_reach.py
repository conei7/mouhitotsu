# 星の確かめ（world2.py などで使う）。2026-12-11 にワールド2の星を直したときに作った。
# star_gap: 決めたスイッチを外した面で届く全部の動きについて、体と星のいちばん近い隙間を出す。
#   計算に出ない道（実機の少し違う跳び）で星に届かないよう、隙間が want マス以上あることを見る。
#   2026-12-11 に作者が 2-3（ファイル 2-5）の星を、計算では要る < を使わずに取ったので作った。
import math
import search, stagekit
from stage import P, World


def gap_to(pos, c):
    import stage
    dx = max(abs(pos[0] - c[0]) - stage.HALF, 0.0)
    dy = max(abs(pos[1] - c[1]) - stage.HALF, 0.0)
    return math.hypot(dx, dy)


def star_gap(name, text, cells, want, label=''):
    """cells: 外すマス [(x, y)]（左の外枠が x=0、下の外枠が y=0）。外した面で届く全部の動き（やられる手は除く）の、
    体と星の隙間のいちばん小さい値を出す。want 以上なら ok"""
    rows_ = text.split(chr(10))
    H = len(rows_)
    g = [list(r) for r in rows_]
    for (x, y) in cells:
        g[H - 1 - y][x] = ' '
    t = chr(10).join(''.join(r) for r in g)
    stars_ = [(x, H - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    base = P.step
    now = [9.0]
    best = [9.0, None]

    def step(s):
        base(s)
        for c in stars_:
            d = gap_to(s.pos, c)
            if d < now[0]:
                now[0] = d
                now.append(s.pos)
    P.step = step
    try:
        start = search.settle(P(World(t)))
        seen = {search.key(start)}
        queue, head = [start], 0
        while head < len(queue) and len(seen) < search.NODE_LIMIT:
            p = queue[head]; head += 1
            for act in search.actions(p):
                now[:] = [9.0]
                q = search.apply(p, act)
                if q is None:
                    continue
                if now[0] < best[0]:
                    best[0], best[1] = now[0], now[-1]
                if q.won:
                    continue
                k = search.key(q)
                if k not in seen:
                    seen.add(k)
                    queue.append(q)
    finally:
        P.step = base
    ok = best[0] >= want
    where = ' at (%.1f,%.1f)' % best[1] if best[1] else ''
    print('    %-58s gap %.2f%s (want %.2f)  %s' % (name + ': star gap ' + label, best[0], where, want, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)
    return best[0]


def star_edge(name, text):
    """星に触れる手のうち、そのままやられる手の数を出す（星のそばのリスク）。届く全部の状態から1手ずつ見る。
    取って生き残る手と、触れてからやられる手の両方があれば ok"""
    rows_ = text.split(chr(10))
    H = len(rows_)
    stars_ = [(x, H - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    base = P.step
    hit = [False]

    def step(s):
        base(s)
        if not s.dead and any(stagekit.star_hit(s.pos, c) for c in stars_):
            hit[0] = True
    P.step = step
    safe = deadly = 0
    try:
        start = search.settle(P(World(text)))
        seen = {search.key(start)}
        queue, head = [start], 0
        while head < len(queue) and len(seen) < search.NODE_LIMIT:
            p = queue[head]; head += 1
            for act in search.actions(p):
                hit[0] = False
                q = search.apply(p, act)
                if hit[0]:
                    if q is None:
                        deadly += 1
                    else:
                        safe += 1
                if q is None or q.won:
                    continue
                k = search.key(q)
                if k not in seen:
                    seen.add(k)
                    queue.append(q)
    finally:
        P.step = base
    ok = safe > 0 and deadly > 0
    print('    %-58s %d safe, %d die after touching  %s' % (name + ': star moves', safe, deadly, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)
