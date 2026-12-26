# マップ部屋の扉ごとに、届くかどうかと、どのスイッチが要るかを自動探索で調べる。
# 使い方: python tools/stage_check/hub_doors.py Assets/Maps/World1/hub.txt
#
# 扉を1つだけゴールに置き換えて search.py にかける。続けてスイッチを1個ずつ外して探し直す。
# 箱のある部屋では「箱を外しても届く」と出ることがある。箱が無いと重力を戻す人がいなくなり、壁を歩けてしまうため。
# そういう部屋の決まりは、部屋ごとのスクリプトで search.explore を使って確かめる。
# 後の面の扉ほど要るスイッチが多くなっていれば、部屋が「覚えたことを使わないと届かない」作りになっている。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search


def main(path):
    lines = search.load(path).split('\n')
    height = len(lines)
    # D は面の扉、N は次のワールドへの扉、P は前のワールドへの扉
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    links = sorted(((height - 1 - r, x, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in 'NP'))
    switches_and_more = [(x, height - 1 - r, c) for r, line in enumerate(lines) for x, c in enumerate(line)
                         if c in '<>^vB' or '0' <= c <= '9']
    switches = [(x, height - 1 - r, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in '<>^v']

    def variant(goal, drop=None):
        out = []
        for r, line in enumerate(lines):
            y = height - 1 - r
            row = ''
            for x, c in enumerate(line):
                if c in 'DNP':
                    c = 'G' if (y, x) == goal else ' '
                elif drop is not None and (x, y) == drop:
                    c = ' '
                row += c
            out.append(row)
        return '\n'.join(out)

    targets = [('door %2d' % (i + 1), d) for i, d in enumerate(doors)] + [('link  %s' % c, (y, x)) for (y, x, c) in links]
    ok = True
    for name, door in targets:
        sol, nodes, status = search.search(variant(door))
        if sol is None:
            print('%s at (%d,%d): NOT FOUND (%s)' % (name, door[1], door[0], status))
            ok = False
            continue
        needs = []
        for (x, y, c) in switches_and_more:
            without, _, _ = search.search(variant(door, (x, y)))
            if without is None:
                needs.append(c)
        print('%s at (%d,%d): reachable, needs %s' % (name, door[1], door[0], ' '.join(needs) if needs else 'nothing'))
    return ok


def returns(path):
    """部屋で R を押すかやられると、最後に入った扉の前に、仕掛けが初めの状態のまま立つ。
    どの扉の前からでも、初めの場所（S）へ戻れるかを調べる。戻れない扉があると、そこで行き止まりになる"""
    lines = search.load(path).splitlines()
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    ok = True
    for i, door in enumerate(doors):
        out = []
        for r, line in enumerate(lines):
            y = height - 1 - r
            row = ''
            for x, c in enumerate(line):
                if c == 'S': c = 'G'
                elif c in 'DNP': c = 'S' if (y, x) == door else ' '
                row += c
            out.append(row)
        sol, nodes, status = search.search(chr(10).join(out))
        if sol is None: ok = False
        print('from door %2d at (%d,%d): %s' % (i + 1, door[1], door[0], 'can return to the start' if sol is not None else 'CANNOT RETURN (%s)' % status))
    return ok


def keep(text, numbers):
    """numbers に入っている扉だけを残したマップ。番号は下の段から、同じ段は左から数える（ゲームと同じ）"""
    rows = [list(r) for r in text.split('\n')]
    doors = sorted((-r, c) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == 'D')
    for n, (r, c) in enumerate(doors, 1):
        if n not in numbers:
            rows[-r][c] = ' '
    return '\n'.join(''.join(r) for r in rows)


def spacing(path):
    """扉の名前が重ならない並びかを見る。同じ段の扉は2マス以上、ワールドの扉とは3マス以上あける。
    同じ壁に付く扉は、縦に2マス以上あける。「ワールド2」のような長い名前は、面の名前の倍ほどの幅になる"""
    lines = search.load(path).splitlines()
    height = len(lines)
    doors = [(x, height - 1 - r, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in 'DNP']
    ok = True
    for i, (x1, y1, c1) in enumerate(doors):
        for (x2, y2, c2) in doors[i + 1:]:
            link = c1 in 'NP' or c2 in 'NP'
            if y1 == y2 and abs(x1 - x2) < (3 if link else 2):
                print('doors too close: (%d,%d) %s and (%d,%d) %s' % (x1, y1, c1, x2, y2, c2))
                ok = False
            if x1 == x2 and abs(y1 - y2) < 2:
                print('doors too close: (%d,%d) %s and (%d,%d) %s' % (x1, y1, c1, x2, y2, c2))
                ok = False
    if ok:
        print('door names do not overlap')
    return ok


def expect_needs(path, expected):
    """扉ごとに、外すと届かなくなるスイッチとボタンを出す。決めたとおりかを見る。
    同じ向きのスイッチが2つある部屋では、どちらを外しても届かないときだけ「要る」と数える"""
    lines = search.load(path).split(chr(10))
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    items = [(x, height - 1 - r, c) for r, line in enumerate(lines) for x, c in enumerate(line)
             if c in '<>^v' or '0' <= c <= '9']
    kinds = sorted(set(c for (_, _, c) in items))

    def variant(door, kind=None):
        rows = []
        for r, line in enumerate(lines):
            y = height - 1 - r
            row = ''
            for x, c in enumerate(line):
                if c in 'DNP':
                    c = 'G' if (y, x) == door else ' '
                elif kind is not None and c == kind:
                    c = ' '
                row += c
            rows.append(row)
        return chr(10).join(rows)

    ok = True
    for i, door in enumerate(doors):
        got = set()
        for kind in kinds:
            sol, _, _ = search.search(variant(door, kind))
            if sol is None:
                got.add(kind)
        good = i < len(expected) and got == expected[i]
        ok &= good
        want = ' '.join(sorted(expected[i])) if i < len(expected) else '?'
        print('door %2d needs %-12s %s' % (i + 1, ' '.join(sorted(got)) or 'nothing', 'ok' if good else 'NG (expected %s)' % (want or 'nothing')))
    return ok



def opened(path):
    """関所（=）を消したマップを path の横に書き、その場所を返す。関所はワールドの面を半分クリアすると消える。
    扉や戻り道は、関所が開いた後の部屋で確かめる"""
    text = search.load(path)
    out = os.path.splitext(path)[0] + '_open.txt'
    io.open(out, 'w', newline=chr(10)).write(text.replace('=', ' '))
    return out


def gate(path):
    """関所が閉じている間は次のワールドへの扉（N）へ届かず、開くと届くかを調べる。
    閉じている間も、面の扉にはすべて届くかを見る（扉の鍵は別に効く）"""
    lines = search.load(path).split(chr(10))
    height = len(lines)
    if not any('=' in line for line in lines):
        print('no gate (=) in this room')
        return True
    places = [(height - 1 - r, x, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in 'DN']

    def variant(goal, open_gate):
        rows = []
        for r, line in enumerate(lines):
            y = height - 1 - r
            row = ''
            for x, c in enumerate(line):
                if c in 'DNP':
                    c = 'G' if (y, x) == goal else ' '
                elif c == '=' and open_gate:
                    c = ' '
                row += c
            rows.append(row)
        return chr(10).join(rows)

    ok = True
    for (y, x, c) in places:
        if c != 'N':
            continue
        closed_sol, _, _ = search.search(variant((y, x), False))
        open_sol, _, _ = search.search(variant((y, x), True))
        good = closed_sol is None and open_sol is not None
        ok &= good
        print('N at (%d,%d): gate closed %s, gate open %s %s' % (
            x, y, 'blocked' if closed_sol is None else 'REACHABLE', 'reachable' if open_sol else 'BLOCKED', 'ok' if good else 'NG'))
    blocked = [(x, y) for (y, x, c) in places if c == 'D' and search.search(variant((y, x), False))[0] is None]
    ok &= not blocked
    print('with the gate closed: ' + ('every stage door is reachable' if not blocked else 'CANNOT REACH doors at %s' % blocked))
    return ok


if __name__ == '__main__':
    main(sys.argv[1])


def _places(lines):
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    links = sorted(((height - 1 - r, x, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in 'NP'))
    start = [(height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'S']
    names = ['door %d' % (i + 1) for i in range(len(doors))] + [c for (_, _, c) in links] + ['S']
    spots = doors + [(y, x) for (y, x, _) in links] + start
    return names, spots


def _from(lines, spot):
    """扉や初めの場所の文字を消し、spot に S を置いたマップ"""
    height = len(lines)
    rows = []
    for r, line in enumerate(lines):
        y = height - 1 - r
        rows.append(''.join(('S' if (y, x) == spot else ' ') if c in 'DNPS' else c for x, c in enumerate(line)))
    return chr(10).join(rows)


def tour(path):
    """部屋で R を押すかやられると、最後に入った扉の前に、仕掛けが初めの状態のまま立つ。
    どの扉の前からでも、ほかの全部の扉と、前後のワールドへの扉へ行けるかを調べる。
    returns は初めの場所へ戻れるかしか見ない。戻った先で仕掛けが元に戻らず、どこへも行けなくなる部屋を見逃した"""
    lines = search.load(path).splitlines()
    names, spots = _places(lines)
    ok = True
    for i, spot in enumerate(spots):
        seen = set()
        moves = search.explore(_from(lines, spot))
        for (p, a, q) in moves:
            for j, (y, x) in enumerate(spots):
                if j not in seen and abs(q.pos[0] - x) < 0.9 and abs(q.pos[1] - y) < 0.9:
                    seen.add(j)
        seen.add(i)
        missing = [names[j] for j in range(len(spots)) if j not in seen]
        ok &= not missing
        print('from %-7s at (%d,%d): %s' % (names[i], spot[1], spot[0], 'can reach every door' if not missing else 'CANNOT REACH ' + ', '.join(missing)))
    return ok


def _explore_from(start):
    """start（settle 済みの状態）から届く状態を全部調べる。search.explore と同じ手順"""
    moves = []
    seen = {search.key(start)}
    queue = [start]
    head = 0
    while head < len(queue) and len(seen) < search.NODE_LIMIT:
        p = queue[head]; head += 1
        for act in search.actions(p):
            q = search.apply(p, act)
            if q is None:
                continue
            moves.append((p, act, q))
            if q.won:
                continue
            qk = search.key(q)
            if qk not in seen:
                seen.add(qk)
                queue.append(q)
    return moves


def _state(q):
    """扉に入ったときに覚える仕掛けの状態（HubMemory と同じもの）。箱の位置は0.25マスで丸める"""
    return (frozenset(c for c, v in q.on.items() if v), tuple(q.sec),
            frozenset(ch for ch, v in q.tog.items() if v),
            tuple((round(b[0] * 4) / 4, round(b[1] * 4) / 4) for b in q.boxes))


def _returned(q):
    """扉に入ったときの状態 q から、面を終えて戻ってきた状態を作る。場所と仕掛けはそのまま、待ち時間は消える"""
    r = search.clone(q)
    r.cool = {}
    r.v = (0.0, 0.0)
    r.h = 0
    return r


def remembered(path, limit=300, route=None):
    """面の扉に立って入ると、そのときの場所とスイッチ・ボタン・箱の状態を覚え、その面から戻るとその状態に戻る（HubMemory.cs）。
    空中で入ったときと、箱のある部屋では覚えない。初めの場所から行ける「扉と状態の組」を、戻った先からさらに行ける組まで全部集める。
    どの組からでも、初めの場所（S）とほかの全部の扉と前後のワールドへの扉へ行けるかを調べる。
    部屋で R を押すかやられると、仕掛けは初めに戻る。そちらは tour と returns が受け持つ。
    route は扉ごとの「順に進んだときのスイッチ」（入っている記号を並べたもの）。渡すと、その状態で戻ったときだけ
    後ろの扉と次のワールドへ行けることを求める。ほかの状態で行き詰まる組は数えて出すだけにする（R で抜けられる）"""
    lines = search.load(path).splitlines()
    names, spots = _places(lines)
    door_count = sum(1 for n in names if n.startswith('door '))
    world = search.World(_from(lines, spots[-1]))
    if world.boxes:
        # 箱のある部屋は覚えない。戻ると仕掛けは初めの状態になる。確かめるのは tour と returns
        print('room has a box: nothing is remembered (tour and returns cover it)')
        return True
    first = search.settle(search.P(world))
    todo = [(len(spots) - 1, first)]
    done = set()
    ok = True
    failed = 0
    soft = []
    while todo and len(done) < limit:
        i, start = todo.pop(0)
        k = (i, _state(start))
        if k in done:
            continue
        done.add(k)
        moves = _explore_from(start)
        seen = {i}
        # 扉ごと・状態ごとに、扉のいちばん近くに立った状態を1つ選ぶ
        nearest = {}
        for (p, a, q) in moves:
            for j, (y, x) in enumerate(spots):
                dx = abs(q.pos[0] - x); dy = abs(q.pos[1] - y)
                if dx < 0.9 and dy < 0.9:
                    seen.add(j)
                    if j < door_count and q.gr and not q.won:
                        nk = (j, _state(q))
                        if nk not in done and (nk not in nearest or dx + dy < nearest[nk][0]):
                            nearest[nk] = (dx + dy, q)
        for nk, (_, q) in nearest.items():
            todo.append((nk[0], _returned(q)))
        missing = [names[j] for j in range(len(spots)) if j not in seen]
        if missing:
            symbols = tuple(sorted(world.sw[c] for c in k[1][0]))
            on = ' '.join(symbols) or '-'
            if route is not None and i < door_count:
                if symbols != tuple(sorted(route[i])):
                    soft.append('%s[%s]' % (names[i], on))
                    continue
                missing = [names[j] for j in range(len(spots)) if j not in seen and (i < j < door_count or names[j] == 'N')]
                if not missing:
                    continue
            ok = False
            failed += 1
            print('back at %-7s (%.1f,%.1f) with switches on [%s] buttons %s: CANNOT REACH %s' % (
                names[i], start.pos[0], start.pos[1], on, sorted(k[1][2]) or '-', ', '.join(missing)))
    print('door and switch states checked: %d%s, stuck: %d' % (len(done), ' (stopped at the limit)' if todo else '', failed))
    if soft:
        print('  off the route, only R gets out: ' + ' '.join(sorted(set(soft))))
    return ok and not todo


def _mech(q):
    """スイッチ・ボタン・箱の状態。これが変わる手は「仕掛けを使った」と数える"""
    return (frozenset(c for c, v in q.on.items() if v), tuple(q.sec),
            frozenset(ch for ch, v in q.tog.items() if v),
            tuple((round(b[0] * 4), round(b[1] * 4)) for b in q.boxes))


def _without_mechanics(start, jumps):
    """start から、仕掛けの状態を変えずに行ける状態を全部返す。jumps が偽なら歩く手だけ"""
    m0 = _mech(start)
    seen = {search.key(start)}
    queue = [start]
    head = 0
    while head < len(queue) and len(seen) < search.NODE_LIMIT:
        p = queue[head]; head += 1
        for act in search.actions(p):
            if not jumps and act[0] != 'walk':
                continue
            q = search.apply(p, act)
            if q is None or q.won or _mech(q) != m0:
                continue
            k = search.key(q)
            if k not in seen:
                seen.add(k)
                queue.append(q)
    return queue


def steps(path, free=2, limit=300):
    """扉は低い所から順に面へ割り当てる。次の扉へ行くのに、そのワールドの仕掛けを使わせたい（2026-12-09）。
    初めの場所と面から戻った先から行ける「扉と仕掛けの状態の組」を全部集めて、次の2つを確かめる。
    - 歩くだけ（跳ばない・仕掛けに触れない）では、後の扉へ行けない。前の扉へ歩いて戻るのはよい
    - 仕掛けが初めの状態（R を押した後）なら、跳ぶだけでは後の扉へ行けない。初めの free 個の扉は除く
    傾けたまま跳ぶだけで次の扉へ行ける組は、数だけ出す（傾けたこと自体が仕掛けを使っている）
    箱のある部屋は、面から戻ると仕掛けがいつも初めに戻る（HubMemory.cs）。扉の前に立つのは初めの状態のときだけなので、
    初めの場所と各扉の前だけを調べる。面に入らずに扉の前を通り過ぎるときの状態は見ない"""
    lines = search.load(path).splitlines()
    names, spots = _places(lines)
    door_count = sum(1 for n in names if n.startswith('door '))
    world = search.World(_from(lines, spots[-1]))
    first = search.settle(search.P(world))
    m_init = _mech(first)
    todo = [(len(spots) - 1, first)]
    # R を押した後: 扉の前に初めの状態で立つ
    for j in range(door_count):
        p = search.settle(search.P(search.World(_from(lines, spots[j]))))
        if p is not None:
            todo.append((j, p))
    done = set()
    stands = []
    resets = bool(world.boxes)
    while todo and len(done) < limit:
        i, start = todo.pop(0)
        k = (i, _state(start))
        if k in done:
            continue
        done.add(k)
        stands.append((i, start))
        if resets:
            continue
        nearest = {}
        for (p, a, q) in _explore_from(start):
            if not q.gr or q.won:
                continue
            for j in range(door_count):
                y, x = spots[j]
                dx = abs(q.pos[0] - x); dy = abs(q.pos[1] - y)
                if dx < 0.9 and dy < 0.9:
                    nk = (j, _state(q))
                    if nk not in done and (nk not in nearest or dx + dy < nearest[nk][0]):
                        nearest[nk] = (dx + dy, q)
        for nk, (_, q) in nearest.items():
            todo.append((nk[0], _returned(q)))

    def touched(states, after):
        targets = [j for j in range(door_count) if j > after] + [j for j, n in enumerate(names) if n == 'N']
        out = set()
        for q in states:
            for j in targets:
                y, x = spots[j]
                if abs(q.pos[0] - x) < 0.9 and abs(q.pos[1] - y) < 0.9:
                    out.add(j)
        return out

    ok = True
    tilted = []
    for i, start in stands:
        after = i if i < door_count else -1
        on = ' '.join(sorted(world.sw[c] for c in _state(start)[0])) or '-'
        walked = touched(_without_mechanics(start, False), after)
        if walked:
            ok = False
            print('from %-7s with [%s]: WALKS TO %s' % (names[i], on, ', '.join(names[j] for j in sorted(walked))))
        jumped = touched(_without_mechanics(start, True), after) - walked
        jumped = {j for j in jumped if j >= free}
        if jumped and _mech(start) == m_init:
            ok = False
            print('from %-7s with nothing on: JUMPS TO %s without using anything' % (names[i], ', '.join(names[j] for j in sorted(jumped))))
        elif jumped:
            tilted.append('%s[%s]->%s' % (names[i], on, ','.join(names[j].replace('door ', '') for j in sorted(jumped))))
    print('steps: %d door and switch states%s. %s' % (
        len(stands), ' (stopped at the limit)' if todo else '',
        'every later door needs walking off and a jump or a mechanic' if ok else 'NG'))
    if tilted:
        print('  reached by jumping while already tilted: ' + ' '.join(tilted))
    return ok and not todo
