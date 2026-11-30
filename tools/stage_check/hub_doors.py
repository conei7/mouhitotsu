# マップ部屋の扉ごとに、届くかどうかと、どのスイッチが要るかを自動探索で調べる。
# 使い方: python tools/stage_check/hub_doors.py Assets/Maps/World1/hub.txt
#
# 扉を1つだけゴールに置き換えて search.py にかける。続けてスイッチを1個ずつ外して探し直す。
# 箱のある部屋では「箱を外しても届く」と出ることがある。箱が無いと重力を戻す人がいなくなり、壁を歩けてしまうため。
# そういう部屋の決まりは、部屋ごとのスクリプトで search.explore を使って確かめる。
# 後の面の扉ほど要るスイッチが多くなっていれば、部屋が「覚えたことを使わないと届かない」作りになっている。
import os, sys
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
    """面から戻ると、その面の扉の前に立つ。仕掛けは初めの状態に戻っている。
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


if __name__ == '__main__':
    main(sys.argv[1])
