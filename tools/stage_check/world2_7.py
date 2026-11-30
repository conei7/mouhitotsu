# 2-7 を書き出し、想定の解き方と抜け道を再生で確かめる
# 使い方: python tools/stage_check/world2_7.py Assets/Maps/World2
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage
from stage import solve

stage.SPIKE_HALF = 0.3


def room(w, h, items):
    g = [[' '] * w for _ in range(h)]
    for x in range(w):
        g[0][x] = '#'; g[h - 1][x] = '#'
    for y in range(h):
        g[y][0] = '#'; g[y][w - 1] = '#'
    for (x, y, s) in items:           # 左下原点のマス座標。床の上が y=1
        for i, c in enumerate(s):
            g[h - 1 - y][x + i] = c
    return '\n'.join(''.join(r) for r in g)


# 2-7: 右を足して右の壁を上がり、壁の途中の上スイッチで下を打ち消す。
# 重力が真横になると右の壁が床になるので、出っ張りを跳び越えられる。
M = room(22, 13, [(2, 1, 'S'), (6, 1, '>'), (20, 5, '^'), (19, 9, '##'), (20, 11, 'G')])

out = sys.argv[1]
io.open(os.path.join(out, '2-7.txt'), 'w', newline='\n').write(M)
print(M)
print()

always = lambda p: True
pure_right = lambda p: p.sec == [1.0, 1.0]

for y0 in (5.3, 5.9, 6.4, 6.8, 7.0):
    solve('2-7 jump on the wall at y>=%.1f' % y0, M, [
        (always, ('h', 1)),
        (lambda p, y0=y0: pure_right(p) and p.gr and p.n == (-1, 0) and p.pos[1] >= y0, ('jump', 0)),
    ], maxt=14)

solve('2-7 no jump: walk into the ledge (should fail)', M, [(always, ('h', 1))], maxt=8)
solve('2-7 no up switch: jump on the wall under diagonal (should fail)', M.replace('^', ' '), [
    (always, ('h', 1)),
    (lambda p: p.gr and p.n == (-1, 0) and p.pos[1] >= 6.2, ('jump', 0)),
], maxt=8)
solve('2-7 no up switch: Q jump (should fail)', M.replace('^', ' '), [
    (always, ('h', 1)),
    (lambda p: p.gr and p.n == (-1, 0) and p.pos[1] >= 6.2, ('jump', -1)),
], maxt=8)
solve('2-7 no up switch: E jump (should fail)', M.replace('^', ' '), [
    (always, ('h', 1)),
    (lambda p: p.gr and p.n == (-1, 0) and p.pos[1] >= 6.2, ('jump', 1)),
], maxt=8)
solve('2-7 no switches: jump at the wall (should fail)', M.replace('>', ' '), [
    (always, ('h', 1)),
    (lambda p: p.gr and p.pos[0] >= 19.5, ('jump', 0)),
], maxt=8)
