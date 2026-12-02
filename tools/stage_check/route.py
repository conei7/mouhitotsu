# 作者の想定解どおりに面を通れるかを確かめる。
# 想定解は tools/stage_check/routes/<面のファイル> に置く。中身は面と同じ大きさの文字の絵で、
# 通る場所に印を書いたもの。面と違う字の所が印になる。印は字の順（1〜9、a〜z）にたどる。
# 印は立って止まれる場所に置く。S から1つめの印、印から次の印、最後の印から G までの区間ごとに解けるかを見る。
# 面の中に印を書いてはいけない。a〜j や k〜t は切り替え壁の記号なので、ゲームでは壁になる。
#
# 使い方（プロジェクトのフォルダで）:
#   python tools/stage_check/route.py World1/1-5.txt            Assets/Maps の面を見る
#   python tools/stage_check/route.py World1/1-5.txt --server   家のサーバーにある面を見る（書き換えない）
import io, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import stage, search
stage.SPIKE_HALF = 0.3
search.SLOW_MOVES = True

ROOT = os.path.normpath(os.path.join(HERE, '..', '..'))
NEAR = 1.5      # 一番短い解き方がこの距離（マス）まで印に寄れば、印を通ったと見なす


def clean(t):
    return t.replace('\r', '').strip('\n')


def read_map(name, server):
    if server:
        sys.path.insert(0, os.path.join(ROOT, 'tools', 'web'))
        import sbc_sync
        return clean(sbc_sync.remote()['files'][name])
    return clean(io.open(os.path.join(ROOT, 'Assets', 'Maps', name), encoding='utf-8').read())


def marks(text, route):
    a, b = text.split('\n'), route.split('\n')
    if len(a) != len(b) or any(len(x) != len(y) for x, y in zip(a, b)):
        sys.exit('想定解の絵の大きさが面と違う。面を直したら想定解も写し直す')
    found = {}
    for r, (x, y) in enumerate(zip(a, b)):
        for c, (p, q) in enumerate(zip(x, y)):
            if p != q:
                if q in found:
                    sys.exit('印 %s が2つある' % q)
                if p != ' ':
                    sys.exit('印 %s が空いていない所（%s）に置いてある' % (q, p))
                found[q] = (r, c)
    return [(k, found[k]) for k in sorted(found)]


def place(text, start, goal):
    g = [list(r) for r in text.split('\n')]
    for r, row in enumerate(g):
        for c, ch in enumerate(row):
            if ch in 'SG':
                g[r][c] = ' '
    g[start[0]][start[1]] = 'S'
    g[goal[0]][goal[1]] = 'G'
    return '\n'.join(''.join(r) for r in g)


def find(text, ch):
    for r, row in enumerate(text.split('\n')):
        if ch in row:
            return (r, row.index(ch))


def path_points(text, sol):
    p = search.settle(stage.P(stage.World(text)))
    pts = [p.pos]
    for act in sol:
        p = search.apply(p, act)
        pts.append(p.pos)
    return pts


def main(argv):
    args = [a for a in argv if not a.startswith('--')]
    if not args:
        sys.exit('面のファイル名を渡す（例 World1/1-5.txt）')
    name = args[0]
    text = read_map(name, '--server' in argv)
    rpath = os.path.join(HERE, 'routes', name)
    if not os.path.exists(rpath):
        sys.exit('想定解が無い: %s' % rpath)
    points = marks(text, clean(io.open(rpath, encoding='utf-8').read()))
    h = len(text.split('\n'))
    names = ['S'] + [k for k, _ in points] + ['G']
    cells = [find(text, 'S')] + [rc for _, rc in points] + [find(text, 'G')]

    ok = True
    print('%s  印 %s' % (name, ' '.join(k for k, _ in points)))
    for i in range(len(cells) - 1):
        leg = place(text, cells[i], cells[i + 1])
        sol, _, status = search.search(leg)
        good = sol is not None
        ok &= good
        print('  %s -> %s  %s' % (names[i], names[i + 1], 'ok' if good else 'NG（つながらない: %s）' % status))

    sol, _, status = search.search(text)
    if sol is None:
        print('  面全体: NG（解けない: %s）' % status)
        return 1
    pts = path_points(text, sol)
    skipped = []
    j = 0
    for k, (r, c) in points:
        x, y = c, h - 1 - r
        hit = next((n for n in range(j, len(pts)) if abs(pts[n][0] - x) <= NEAR and abs(pts[n][1] - y) <= NEAR), None)
        if hit is None:
            skipped.append(k)
        else:
            j = hit
    total, dead, _ = search.dead_ends(text)
    print('  面全体: 解ける。詰む所 %d' % dead)
    if skipped:
        print('  一番短い解き方は印 %s を通らない。近道があるかもしれない' % ' '.join(skipped))
    else:
        print('  一番短い解き方は印を順に全部通る')
    print('ok' if ok and dead == 0 else 'NG')
    return 0 if ok and dead == 0 else 1


if __name__ == '__main__':
    sys.exit(main(sys.argv[1:]))
