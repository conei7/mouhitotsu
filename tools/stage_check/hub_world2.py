# ワールド2のマップ部屋を書き出し、すべての扉に届くことと、手順を飛ばして届かないことを再生で確かめる
# 使い方: python tools/stage_check/hub_world2.py Assets/Maps/World2
#
# 扉は下にあるものから順に 1, 2, 3... と面を割り当てる（同じ高さなら左から）。
# 高い所の扉ほど後の面で、その面までに覚えたことを使わないと届かない。
# いちばん上の3つは天井の高さにある。棚の上から普通に跳んでも届かない（自動探索で確かめた）。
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


W, H = 22, 13
DOORS = [
    (2, 1), (5, 1),              # 2-1, 2-2: 床。何も要らない
    (13, 5), (15, 5), (19, 5),   # 2-3〜2-5: 崖の上。右を足して崖を上がる
    (6, 7), (8, 7),              # 2-6, 2-7: 棚の上。左で打ち消してから跳ぶ
    (1, 11),                     # 2-8: 左の壁のいちばん上。浮いて壁を歩く
    (10, 11),                    # 2-9: 天井。浮いて棚から真上へ飛ぶ
    (20, 11),                    # 2-10: 右の壁のいちばん上。壁から壁へまっすぐ飛ぶ
]
STRUCTURE = (block(12, 1, 20, 4) +      # 崖（4マス。跳んでは上がれない）
             block(1, 6, 10, 6) +       # 左上の棚
             [(3, 1, 'S'),
              (6, 1, 'P'),              # 前のワールドへの扉。入口のそばに置く
              (8, 1, '>'),              # 床: 右を足す
              (14, 5, '<'),             # 崖の上: 左を足して打ち消す。端に寄せて、踏んですぐ跳んでも棚に届くようにする
              (3, 7, '^'),              # 棚: 上を足して浮く
              (20, 8, 'X'),             # 右の壁を歩いて上がれないようにする
              (7, 11, 'X'), (13, 11, 'X'),    # 天井を歩いて行けないようにする
              (17, 11, 'N')])                 # 次のワールドへの扉。天井にあり、浮かないと届かない

HUB = room(W, H, STRUCTURE + [(x, y, 'D') for (x, y) in DOORS])
out = sys.argv[1]
io.open(os.path.join(out, 'hub.txt'), 'w', newline='\n').write(HUB)
print(HUB); print()


def with_goal(index, remove=''):
    """index 番目の扉だけをゴールに置き換えたマップ。remove に入れたスイッチは取り除く"""
    x, y = DOORS[index]
    text = room(W, H, STRUCTURE + [(x, y, 'G')])
    for c in remove:
        text = text.replace(c, ' ')
    return text


always = lambda p: True
cancelled = lambda p: p.on and p.sec == [0.0, 0.0]
floating = lambda p: p.sec == [0.0, 1.0]
on_plateau = lambda p: p.gr and p.n == (0, 1) and p.pos[1] > 4 and p.pos[1] < 5.5 and p.pos[0] > 11.5
on_shelf = lambda p: p.gr and p.n == (0, 1) and p.pos[1] > 6.5 and p.pos[1] < 7.5

to_shelf = [
    (always, ('h', 1)),
    (cancelled, ('h', -1)),
    (lambda p: cancelled(p) and on_plateau(p) and p.pos[0] <= 13.0, ('jump', 0)),
]

print('--- 届くこと')
solve('door 1 (floor)', with_goal(0), [(always, ('h', -1))], maxt=6)
solve('door 2 (floor)', with_goal(1), [(always, ('h', 1))], maxt=6)
for i in (2, 3, 4):
    solve('door %d (plateau): add right, climb the cliff' % (i + 1), with_goal(i), [(always, ('h', 1))], maxt=10)
for i in (5, 6):
    solve('door %d (shelf): cancel, jump to the shelf' % (i + 1), with_goal(i), to_shelf, maxt=12)
solve('door 8 (left wall): float, walk up the wall', with_goal(7), to_shelf, maxt=16)
solve('door 9 (ceiling): float, jump straight up from the shelf', with_goal(8), to_shelf + [
    (floating, ('h', 1)),
    (lambda p: floating(p) and on_shelf(p) and p.pos[0] >= 9.7, ('h', 0)),
    (lambda p: floating(p) and on_shelf(p) and p.h == 0 and p.pos[0] >= 9.7, ('jump', 0)),
], maxt=16)
for y0 in (9.0, 9.6, 10.0):
    solve('door 10 (right wall): fly from the left wall at y>=%.1f' % y0, with_goal(9), to_shelf + [
        (lambda p, y0=y0: floating(p) and p.gr and p.n == (1, 0) and p.pos[1] >= y0, ('h', 0)),
        (lambda p: floating(p) and p.h == 0 and p.gr and p.n == (1, 0), ('jump', 0)),
        (lambda p: floating(p) and p.gr and p.n == (-1, 0), ('h', 1)),
    ], maxt=20)

print('--- 手順を飛ばすと届かないこと')
solve('door 3 without the right switch (should fail)', with_goal(2, '>'), [
    (always, ('h', 1)), (lambda p: p.gr and p.pos[0] >= 9.5, ('jump', 0))], maxt=6)
solve('door 6 without cancelling (should fail)', with_goal(5, '<'), [
    (always, ('h', 1)),
    (lambda p: on_plateau(p) and p.pos[0] >= 15, ('h', -1)),
    (lambda p: on_plateau(p) and p.h == -1 and p.pos[0] <= 12.6, ('jump', 0))], maxt=10)
solve('door 8 without floating (should fail)', with_goal(7, '^'), to_shelf, maxt=10)
solve('door 9: walk along the ceiling from the left (should die)', with_goal(8), to_shelf + [
    (lambda p: floating(p) and p.gr and p.n == (1, 0) and p.pos[1] >= 10.0, ('h', -1))], maxt=22)
solve('door 10: fly to the right wall low, then climb (should die)', with_goal(9), to_shelf + [
    (floating, ('h', 1)),
    (lambda p: floating(p) and p.gr and p.n == (1, 0) and p.pos[0] > 10.5, ('h', 0)),
    (lambda p: floating(p) and p.gr and p.n == (1, 0) and p.pos[0] > 10.5 and p.h == 0, ('jump', 0)),
    (lambda p: floating(p) and p.gr and p.n == (-1, 0), ('h', 1))], maxt=22)
solve('door 10 without floating (should fail)', with_goal(9, '^'), to_shelf, maxt=10)
