# ステージの解き方を自動で探す。
#
# 空中では操作できないので、選べるのは「面に立っている間に何をするか」だけ。
# 立っている状態を節にして、歩く・跳ぶを幅優先で試し、ゴールに届く手順があるかを調べる。
#
# 使い方:
#   python tools/stage_check/search.py <マップ.txt> [...]           解けるかを調べる
#   python tools/stage_check/search.py --drop-each <マップ.txt>     スイッチ・箱・ボタンを1個ずつ外しても解けるか（要らないもの探し）
#   python tools/stage_check/search.py --dead-ends <マップ.txt>     そこからはもう解けない状態（やり直すしかない状態）を数える
#
# 注意: 歩く刻みは約0.33マス。見つからないことは「解けない」の証明ではない。
#       スイッチの連続踏みの待ち時間（1秒）は再現している。
#       箱・ボタン・切り替え壁も扱う。ただし、箱が止まるのを待ってから次の手を選ぶ。
#       箱が動いている最中に動く手順（動く箱に飛び乗るなど）は見つけられない。
import copy, math, sys, time, io
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage
from stage import World, P

stage.SPIKE_HALF = 0.3
WALK_STEPS = 2          # 歩く1手の長さ（コマ）
AIR_LIMIT = 500         # 空中にいられる上限（コマ）。これを超えたら行き止まり扱い
NODE_LIMIT = 150000
SLOW_MOVES = False      # True にすると、ゆっくり歩く・ゆっくり歩きながら跳ぶ手も試す（Shift）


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
    q.boxes = list(p.boxes); q.bv = list(p.bv); q.binside = set(p.binside)
    q.tog = dict(p.tog); q.pend = set(p.pend); q.dyn = list(p.dyn)
    return q


def key(p):
    base = (round(p.pos[0] * 4), round(p.pos[1] * 4), p.n, tuple(p.sec), frozenset(c for c, v in p.on.items() if v))
    if not p.boxes and not p.w.toggle:
        return base
    boxes = tuple((round(b[0] * 4), round(b[1] * 4)) for b in p.boxes)
    return base + (boxes, frozenset(c for c, v in p.tog.items() if v), frozenset(p.pend))


def settle(p):
    """面に立って箱も止まるか、やられるか、ゴールするまで進める。そうならなければ None"""
    still = 0
    for _ in range(AIR_LIMIT):
        if p.dead:
            return None
        if p.won:
            return p
        if p.gr and not p.boxes and p.pause <= 1e-9:
            return cooled(p)
        p.step()
        # 箱がある面では、箱が2コマ続けて動かなくなるまで待つ
        still = 0 if (p.moving or not p.gr or p.pause > 1e-9) else still + 1
        if p.boxes and still >= 2 and not p.dead:
            return cooled(p)
    return None


def cooled(p):
    """スイッチやボタンを続けて踏めない時間が残っていたら、その場で待つ。
    状態の見分けに時間を入れていないので、待たないと「もう一度踏む」手を見落とす"""
    if not p.cool:
        return p
    wait = max(p.cool.values()) + stage.COOLDOWN - p.t
    if wait <= 0:
        return p
    p.h = 0
    p.waited = wait        # replay.py が、Editor で同じだけ待つために読む
    for _ in range(int(wait / stage.DT) + 2):
        p.step()
        if p.dead:
            return None
        if p.won:
            return p
    return p


def actions(p):
    g = p.gravity()
    acts = [('walk', -1), ('walk', 1), ('jump', 0), ('jumpwalk', -1), ('jumpwalk', 1)]
    if g == (0.0, 0.0):
        acts += [('diag', -1), ('diag', 1)]
    if SLOW_MOVES:
        acts += [('swalk', -1), ('swalk', 1), ('sjump', -1), ('sjump', 1)]
    return acts


def apply(p, act):
    kind, v = act
    q = clone(p)
    q.slow = kind in ('swalk', 'sjump')
    if kind == 'swalk': kind = 'walk'
    if kind == 'sjump': kind = 'jumpwalk'
    if kind == 'walk':
        q.h = v
        # ゆっくり歩く1手は4倍のコマ数にする。同じ長さだと進みが0.07マスしか無く、状態の見分け（0.25マス）で同じ場所と見なされて先へ進めない
        for _ in range(WALK_STEPS * 4 if q.slow else WALK_STEPS):
            q.step()
            if q.dead: return None
            if q.won or not q.gr: break
    else:
        q.h = v if kind == 'jumpwalk' else 0
        q.jq = v if kind == 'diag' else 0
        q.step()
    q.h = 0 if kind != 'walk' else q.h
    q.waited = 0.0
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


def shaky(p):
    """足場のふちに立っているか。まん中から左右0.25マスの足もとに、どちらか床が無ければ True。
    Editor の跳びは計算より約0.17マス手前に降りるので、ふちに降りる手順は実機で落ちる"""
    if not p.gr:
        return False
    n = p.n
    t = (n[1], -n[0])
    closed = set((int(round(r[0])), int(round(r[1]))) for r in p.wall_rects())
    for s in (-0.25, 0.25):
        x = p.pos[0] - n[0] * 0.6 + t[0] * s
        y = p.pos[1] - n[1] * 0.6 + t[1] * s
        c = (int(round(x)), int(round(y)))
        if c not in p.w.solid and c not in closed and p.w.oneway.get(c) != n:
            return True
    return False


def plain(text, jump_cost=30, limit=NODE_LIMIT):
    """人が遊ぶときに近い手順を探す。歩きを1、跳びを jump_cost と数えて、合計がいちばん小さい手順を返す。
    足場のふちに降りる跳びは、さらに200を足して避ける。
    search は手数だけを数えるので、歩けば済む所でも跳ぶ。手順を Editor で再生するときと、跳ぶ回数を数えるときはこちらを使う"""
    import heapq
    w = World(text)
    if w.start is None or w.goal is None:
        return None
    start = settle(P(w))
    if start is None:
        return None
    sk = key(start)
    best = {sk: 0}
    came = {sk: (None, None)}
    heap = [(0, 0, start)]
    tick = 0
    while heap and len(best) < limit:
        cost, _, p = heapq.heappop(heap)
        pk = key(p)
        if cost > best.get(pk, 1e18):
            continue
        if p.won:
            path = []
            k = ('won',)
            while came[k][0] is not None:
                path.append(came[k][1]); k = came[k][0]
            return list(reversed(path))
        for act in actions(p):
            q = apply(p, act)
            if q is None:
                continue
            c2 = cost + (1 if act[0] in ('walk', 'swalk') else jump_cost)
            if act[0] != 'walk' and not q.won and shaky(q):
                c2 += 200        # ふちに降りる跳びは、ほかに道が無いときだけ使う
            qk = ('won',) if q.won else key(q)
            if c2 < best.get(qk, 1e18):
                best[qk] = c2
                came[qk] = (pk, act)
                tick += 1
                heapq.heappush(heap, (c2, tick, q))
    return None


def dead_ends(text, limit=NODE_LIMIT):
    """届く状態をすべて調べ、そこからゴールへ行けない状態の数を返す。(届く状態の数, 行き止まりの数, 例)"""
    w = World(text)
    start = settle(P(w))
    if start is None:
        return 0, 0, None
    states = {key(start): start}
    back = {}                 # 状態 → その状態へ来られる状態
    wins = set()              # 1手でゴールできる状態
    queue = [start]
    head = 0
    while head < len(queue) and len(states) < limit:
        p = queue[head]; head += 1
        pk = key(p)
        for act in actions(p):
            q = apply(p, act)
            if q is None:
                continue
            if q.won:
                wins.add(pk)
                continue
            qk = key(q)
            back.setdefault(qk, set()).add(pk)
            if qk not in states:
                states[qk] = q
                queue.append(q)
    good = set(wins)
    stack = list(wins)
    while stack:
        k = stack.pop()
        for prev in back.get(k, ()):
            if prev not in good:
                good.add(prev)
                stack.append(prev)
    dead = [k for k in states if k not in good]
    example = states[dead[0]] if dead else None
    return len(states), len(dead), example


def explore(text, limit=NODE_LIMIT):
    """届く状態をすべて調べ、(前の状態, 手, 後の状態) の一覧を返す。後の状態にはゴールした状態も入る。
    「ボタンを押すとき箱は必ずここにある」のような面ごとの決まりを、全部の手順について確かめるのに使う"""
    w = World(text)
    start = settle(P(w))
    moves = []
    if start is None:
        return moves
    seen = {key(start)}
    queue = [start]
    head = 0
    while head < len(queue) and len(seen) < limit:
        p = queue[head]; head += 1
        for act in actions(p):
            q = apply(p, act)
            if q is None:
                continue
            moves.append((p, act, q))
            if q.won:
                continue
            qk = key(q)
            if qk not in seen:
                seen.add(qk)
                queue.append(q)
    return moves


def drop_each(text):
    """スイッチ・箱・ボタンを1個ずつ外して探し直す。(x, y, 文字, 見つかった手順か None) を返す"""
    lines = text.split('\n')
    H = len(lines)
    out = []
    for row, line in enumerate(lines):
        for x, c in enumerate(line):
            if c in '<>^vB' or '0' <= c <= '9':
                dropped = lines[:]
                dropped[row] = line[:x] + ' ' + line[x + 1:]
                s2, _, _ = search('\n'.join(dropped))
                out.append((x, H - 1 - row, c, s2))
    return out


def summarize(path):
    """手順を短くまとめる。跳んだ回数と、連続した歩きをまとめた列"""
    out = []
    for kind, v in path:
        name = {'swalk': 'sL' if v < 0 else 'sR', 'sjump': 'sJL' if v < 0 else 'sJR', 'walk': 'L' if v < 0 else 'R', 'jump': 'J', 'jumpwalk': 'JL' if v < 0 else 'JR', 'diag': 'QL' if v < 0 else 'QR'}[kind]
        if out and out[-1][0] == name:
            out[-1][1] += 1
        else:
            out.append([name, 1])
    return ' '.join(n + (str(c) if c > 1 else '') for n, c in out)


def main(argv):
    drop_flag = '--drop-each' in argv
    if '--dead-ends' in argv:
        for path in [a for a in argv if not a.startswith('--')]:
            total, dead, ex = dead_ends(load(path))
            where = ''
            if ex is not None:
                where = '  e.g. player=(%.1f,%.1f) boxes=%s' % (ex.pos[0], ex.pos[1], [(round(b[0], 1), round(b[1], 1)) for b in ex.boxes])
            print('%-14s states=%d dead ends=%d%s' % (os.path.basename(path), total, dead, where))
        return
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
        if drop_flag and sol is not None:
            for (x, y, c, s2) in drop_each(text):
                verdict = 'still solvable -> not needed' if s2 is not None else 'needed'
                print('    without %s at (%d,%d): %s' % (c, x, y, verdict))


if __name__ == '__main__':
    main(sys.argv[1:])
