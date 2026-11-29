# 1-10 とワールド1のマップ部屋を書き出し、1-10 が解けることと抜け道を再生で確かめる
# 使い方: python tools/stage_check/world1_10.py Assets/Maps/World1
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


def block(x0, y0, x1, y1, c='#'):
    return [(x0, y, c * (x1 - x0 + 1)) for y in range(y0, y1 + 1)]


always = lambda p: True
out = sys.argv[1]

# ---------------------------------------------------------------- 1-10 まとめ
# 1) 右を足して崖を上がる  2) 左を足して打ち消し、棚へ跳ぶ  3) 棚の上スイッチで浮き、壁から壁へ飛ぶ
# ゴールは右の壁の上のほう。右の壁と天井はトゲでふさいであり、歩いては行けない。
M10 = room(22, 12,
           block(12, 1, 20, 4) + block(1, 6, 10, 6) +
           [(2, 1, 'S'), (8, 1, '>'), (16, 5, '<'), (3, 7, '^'),
            (20, 7, 'X'), (12, 10, 'X'), (20, 9, 'G')])
io.open(os.path.join(out, '1-10.txt'), 'w', newline='\n').write(M10)
print(M10); print()

cancelled = lambda p: p.on and p.sec == [0.0, 0.0]
floating = lambda p: p.sec == [0.0, 1.0]

def plan(y0):
    return [
        (always, ('h', 1)),
        (cancelled, ('h', -1)),
        (lambda p: cancelled(p) and p.pos[0] <= 13.0 and p.gr and p.pos[1] > 4, ('jump', 0)),
        (lambda p, y0=y0: floating(p) and p.gr and p.n == (1, 0) and p.pos[1] >= y0, ('h', 0)),
        (lambda p: floating(p) and p.h == 0 and p.gr and p.n == (1, 0), ('jump', 0)),
    ]

for y0 in (8.4, 8.8, 9.2):
    solve('1-10 fly from the left wall at y>=%.1f' % y0, M10, plan(y0), maxt=20)

solve('1-10 float, then walk along the ceiling (should die)', M10, [
    (always, ('h', 1)), (cancelled, ('h', -1)),
    (lambda p: cancelled(p) and p.pos[0] <= 13.0 and p.gr and p.pos[1] > 4, ('jump', 0)),
], maxt=20)
solve('1-10 no cancel: stay on the plateau and climb the right wall (should die)', M10.replace('<', ' '), [
    (always, ('h', 1))], maxt=10)
solve('1-10 no switches (should fail)', M10.replace('>', ' '), [(always, ('h', 1)), (lambda p: p.gr and p.pos[0] >= 9.5, ('jump', 0))], maxt=6)

# ---------------------------------------------------------------- マップ部屋
# 扉 D を下の段に5つ、上の段に5つ。並びは下の段の左から 1〜5、上の段の左から 6〜10。
HUB = room(26, 10,
           block(6, 4, 19, 4) + block(22, 1, 23, 2) +
           [(2, 1, 'S')] +
           [(x, 1, 'D') for x in (7, 10, 13, 16, 19)] +
           [(x, 5, 'D') for x in (7, 10, 13, 16, 19)])
io.open(os.path.join(out, 'hub.txt'), 'w', newline='\n').write(HUB)
print(HUB); print()

# 上の段へ上がれること（段差へ跳び、そこから足場へ跳ぶ）
hub_for_check = HUB.replace('D', ' ').replace('S', ' ', 1)
lines = hub_for_check.split('\n')
# 上の段の左端にゴールを仮置きして、スタートから届くかを見る
row = len(lines) - 1 - 5
lines[row] = lines[row][:6] + 'G' + lines[row][7:]
row_s = len(lines) - 1 - 1
lines[row_s] = lines[row_s][:2] + 'S' + lines[row_s][3:]
solve('hub: reach the upper floor', '\n'.join(lines), [
    (always, ('h', 1)),
    (lambda p: p.gr and p.pos[1] < 2 and p.pos[0] >= 18.5, ('jump', 0)),
    (lambda p: p.gr and p.pos[1] > 2.5 and p.pos[1] < 3.5, ('h', -1)),
    (lambda p: p.gr and p.pos[1] > 2.5 and p.pos[1] < 3.5 and p.h == -1, ('jump', 0)),
], maxt=12)
