# マップ部屋の扉ごとに、届くかどうかと、どのスイッチが要るかを自動探索で調べる。
# 使い方: python tools/stage_check/hub_doors.py Assets/Maps/World1/hub.txt
#
# 扉を1つだけゴールに置き換えて search.py にかける。続けてスイッチを1個ずつ外して探し直す。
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
    for name, door in targets:
        sol, nodes, status = search.search(variant(door))
        if sol is None:
            print('%s at (%d,%d): NOT FOUND (%s)' % (name, door[1], door[0], status))
            continue
        needs = []
        for (x, y, c) in switches_and_more:
            without, _, _ = search.search(variant(door, (x, y)))
            if without is None:
                needs.append(c)
        print('%s at (%d,%d): reachable, needs %s' % (name, door[1], door[0], ' '.join(needs) if needs else 'nothing'))


if __name__ == '__main__':
    main(sys.argv[1])
