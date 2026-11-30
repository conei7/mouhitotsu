# 2-8 と 2-9 を書き出し、想定の解き方と抜け道を再生で確かめる
# 使い方: python tools/stage_check/world2_8to9.py Assets/Maps/World2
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


def column(x, y0, y1, c='#'):
    return [(x, y, c) for y in range(y0, y1 + 1)]


always = lambda p: True
out = sys.argv[1]

# ---------------------------------------------------------------- 2-8 一回転
# 右を押し続けるだけで、床→右の壁→天井→左の壁→床と部屋を一周する。
# スイッチを踏むたびに重力が45°ずつ回り、8個目で元に戻る。
# ゴールはスタートの左。高い柱で仕切ってあり、一周しないと行けない。
M8 = room(22, 12,
          column(8, 1, 4) +
          [(10, 1, 'S'), (13, 1, '>'),
           (20, 5, '^'), (20, 8, '^'),
           (15, 10, '<'), (8, 10, '<'),
           (1, 8, 'v'), (1, 4, 'v'),
           (3, 1, '>'), (5, 1, 'G')])
io.open(os.path.join(out, '2-8.txt'), 'w', newline='\n').write(M8)
print(M8); print()
solve('2-8 hold right: full turn', M8, [(always, ('h', 1))], maxt=30, verbose=False)
solve('2-8 walk left to the pillar (should fail)', M8, [(always, ('h', -1))], maxt=6)
solve('2-8 jump at the pillar (should fail)', M8, [(always, ('h', -1)), (lambda p: p.gr and p.pos[0] <= 9.4, ('jump', 0))], maxt=6)

# ---------------------------------------------------------------- 2-9 高い所で横に落ちる
# ゴールは右の壁の上のほう。壁の下半分はトゲで、床からは上がれない。
# 右を足して塔を上り、塔の上で跳んで上スイッチに触れる。下が打ち消されて真横に落ち、トゲより上の壁に着く。
M9 = room(22, 13,
          column(6, 1, 5) + column(7, 1, 5) +
          column(20, 1, 5, 'X') +
          [(2, 1, 'S'), (4, 1, '>'), (5, 7, '^'), (20, 9, 'G')])
io.open(os.path.join(out, '2-9.txt'), 'w', newline='\n').write(M9)
print(M9); print()

on_tower = lambda x0: (lambda p: p.gr and p.n == (0, 1) and p.pos[1] > 5 and p.pos[0] >= x0)
pure_right = lambda p: p.sec == [1.0, 1.0]
for x0 in (6.0, 6.5, 7.0):
    solve('2-9 jump on the tower at x>=%.1f' % x0, M9, [
        (always, ('h', 1)),
        (on_tower(x0), ('h', 0)),
        (lambda p: p.h == 0 and p.gr and p.pos[1] > 5, ('jump', 0)),
        (lambda p: pure_right(p) and p.gr and p.n == (-1, 0) and p.pos[1] > 9.0, ('h', -1)),
    ], maxt=14)
    solve('2-9 same, but landing below the goal', M9, [
        (always, ('h', 1)),
        (on_tower(x0), ('h', 0)),
        (lambda p: p.h == 0 and p.gr and p.pos[1] > 5, ('jump', 0)),
        (lambda p: pure_right(p) and p.gr and p.n == (-1, 0) and p.pos[1] <= 9.0, ('h', 1)),
    ], maxt=14)

solve('2-9 hold right: walk off the tower (should die)', M9, [(always, ('h', 1))], maxt=8)
solve('2-9 running jump from the tower under diagonal (should die)', M9, [
    (always, ('h', 1)), (on_tower(7.0), ('jump', 0))], maxt=8)
solve('2-9 no right switch (should fail)', M9.replace('>', ' '), [(always, ('h', 1)), (lambda p: p.gr and p.pos[0] >= 3.5, ('jump', 0))], maxt=6)
solve('2-9 running jump at the wall from the floor (should die)', M9.replace('#\n', '#\n'), [
    (always, ('h', 1)), (lambda p: p.gr and p.pos[0] >= 16.0 and p.pos[1] < 2, ('jump', 0))], maxt=10)
