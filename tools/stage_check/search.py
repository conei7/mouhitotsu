# ステージの解き方を自動で探す。
#
# 空中では操作できないので、選べるのは「面に立っている間に何をするか」だけ。
# 立っている状態を節にして、歩く・跳ぶを幅優先で試し、ゴールに届く手順があるかを調べる。
#
# 使い方:
#   python tools/stage_check/search.py <マップ.txt> [...]           解けるかを調べる
#   python tools/stage_check/search.py --drop-each <マップ.txt>     スイッチを1個ずつ外しても解けるか（要らないスイッチ探し）
#
# 注意: 歩く刻みは約0.33マス。見つからないことは「解けない」の証明ではない。
#       スイッチの連続踏みの待ち時間（1秒）は再現している。箱・ボタン・切り替え壁は扱わない。
import copy, math, sys, time, io
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage
from stage import World, P, HALF, SKIN, DT

stage.SPIKE_HALF = 0.3
WALK_STEPS = 2          # 歩く1手の長さ（コマ）
AIR_LIMIT = 500         # 空中にいられる上限（コマ）。これを超えたら行き止まり扱い
NODE_LIMIT = 150000


def fast_cast(self, o, d, dist):
    """World.cast と同じ結果を、近くのマスだけ見て出す"""
    hs = HALF - SKIN
    D = dist + SKIN
    ax = 0 if d[0] != 0 else 1
    pe = 1 - ax
    sg = d[ax]
    lead = o[ax] + sg * hs
    trail = o[ax] - sg * hs
    a0 = min(trail, lead + sg * D)
    a1 = max(trail, lead + sg * D)
    best = None
    for ta in range(int(math.floor(a0 - 0.5)), int(math.ceil(a1 + 0.5)) + 1):
        for tp in range(int(math.floor(o[pe] - hs - 0.5)), int(math.ceil(o[pe] + hs + 0.5)) + 1):
            t = (ta, tp) if ax == 0 else (tp, ta)
            if t not in self.solid:
                continue
            if abs(o[pe] - t[pe]) >= hs + 0.5 - 1e-6:
                continue
            gap = (t[ax] - sg * 0.5 - lead) * sg
            far = (t[ax] + sg * 0.5 - trail) * sg
            if far <= 1e-6 or gap > D:
                continue
            g = max(gap, 0.0)
            if best is None or g < best:
                best = g
    return None if best is None else (max(0.0, best - SKIN), (-d[0], -d[1]))


World.cast = fast_cast


def decode(text):
    """マップエディタの圧縮形式（M2|幅|高さ|文字コード:個数;...）を元のテキストに戻す"""
    text = text.replace('\r', '')
    if not text.startswith('M2|'):
        return text.rstrip('\n')
    _, w, h, payload = text.strip().split('|', 3)
    w = int(w); h = int(h)
    chars = []
    for part in payload.split(';'):
        if not part:
            continue
        code, count = part.split(':')
        chars.append(chr(int(code, 16)) * int(count, 16))
    flat = ''.join(chars)
    return '\n'.join(flat[i * w:(i + 1) * w] for i in range(h))


def load(path):
    text = decode(io.open(path, encoding='utf-8').read())
    return text.replace('_', 'X')      # 落下判定はトゲと同じ扱い


def clone(p):
    q = copy.copy(p)
    q.sec = list(p.sec); q.on = dict(p.on); q.cool = dict(p.cool); q.inside = set(p.inside); q.log = []
    return q


def key(p):
    return (round(p.pos[0] * 4), round(p.pos[1] * 4), p.n, tuple(p.sec), frozenset(c for c, v in p.on.items() if v))


def settle(p):
    """面に立つか、やられるか、ゴールするまで進める。立てなければ None"""
    for _ in range(AIR_LIMIT):
        if p.dead:
            return None
        if p.won or p.gr:
            return p
        p.step()
    return None


def actions(p):
    g = p.gravity()
    acts = [('walk', -1), ('walk', 1), ('jump', 0), ('jumpwalk', -1), ('jumpwalk', 1)]
    if g == (0.0, 0.0):
        acts += [('diag', -1), ('diag', 1)]
    return acts


def apply(p, act):
    kind, v = act
    q = clone(p)
    if kind == 'walk':
        q.h = v
        for _ in range(WALK_STEPS):
            q.step()
            if q.dead: return None
            if q.won or not q.gr: break
    else:
        q.h = v if kind == 'jumpwalk' else 0
        q.jq = v if kind == 'diag' else 0
        q.step()
    q.h = 0 if kind != 'walk' else q.h
    return settle(q)


def search(text, limit=NODE_LIMIT):
    w = World(text)
    if w.start is None or w.goal is None:
        return None, 0, 'no S or G'
    start = settle(P(w))
    if start is None:
        return None, 0, 'cannot land at start'
    seen = {key(start): (None, None)}
    queue = [start]
    head = 0
    while head < len(queue) and len(seen) < limit:
        p = queue[head]; head += 1
        if p.won:
            path = []
            k = key(p)
            while seen[k][0] is not None:
                path.append(seen[k][1]); k = seen[k][0]
            return list(reversed(path)), len(seen), 'ok'
        pk = key(p)
        for act in actions(p):
            q = apply(p, act)
            if q is None:
                continue
            if q.won:
                seen[('won',)] = (pk, act)
                path = [act]
                k = pk
                while seen[k][0] is not None:
                    path.append(seen[k][1]); k = seen[k][0]
                return list(reversed(path)), len(seen), 'ok'
            qk = key(q)
            if qk in seen:
                continue
            seen[qk] = (pk, act)
            queue.append(q)
    return None, len(seen), 'limit' if len(seen) >= limit else 'exhausted'


def summarize(path):
    """手順を短くまとめる。跳んだ回数と、連続した歩きをまとめた列"""
    out = []
    for kind, v in path:
        name = {'walk': 'L' if v < 0 else 'R', 'jump': 'J', 'jumpwalk': 'JL' if v < 0 else 'JR', 'diag': 'QL' if v < 0 else 'QR'}[kind]
        if out and out[-1][0] == name:
            out[-1][1] += 1
        else:
            out.append([name, 1])
    return ' '.join(n + (str(c) if c > 1 else '') for n, c in out)


def main(argv):
    drop_each = '--drop-each' in argv
    paths = [a for a in argv if not a.startswith('--')]
    for path in paths:
        text = load(path)
        name = os.path.basename(path)
        t0 = time.time()
        sol, nodes, status = search(text)
        jumps = sum(1 for a in sol if a[0] != 'walk') if sol else 0
        if sol is not None:
            print('%-14s SOLVED  jumps=%d nodes=%d %.1fs  %s' % (name, jumps, nodes, time.time() - t0, summarize(sol)[:150]))
        else:
            print('%-14s NOT FOUND (%s) nodes=%d %.1fs' % (name, status, nodes, time.time() - t0))
        if drop_each and sol is not None:
            w = World(text)
            lines = text.split('\n')
            H = len(lines)
            for (x, y), c in sorted(w.sw.items()):
                row = H - 1 - y
                dropped = lines[:]
                dropped[row] = dropped[row][:x] + ' ' + dropped[row][x + 1:]
                s2, n2, st2 = search('\n'.join(dropped))
                verdict = 'still solvable -> this switch is not needed' if s2 is not None else 'needed'
                print('    without %s at (%d,%d): %s' % (c, x, y, verdict))


if __name__ == '__main__':
    main(sys.argv[1:])
