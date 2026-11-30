# ワールド2の追加ステージを書き出し、想定の解き方と抜け道を再生で確かめる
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
    lines = [''.join(r) for r in g]
    assert all(len(l) == w for l in lines)
    return '\n'.join(lines)


def block(x0, y0, x1, y1, c='#'):
    return [(x0, y, c * (x1 - x0 + 1)) for y in range(y0, y1 + 1)]


S = {}
# 2-4: 左右どちらを足すか選ぶ。ゴールは左の壁の上
S['2-4'] = room(22, 10, [(11, 1, 'S'), (16, 1, '>'), (6, 1, '<'), (1, 8, 'G')])

# 2-5: 右を足して崖を上がり、左を足して打ち消してから左上の棚へ跳ぶ
# 打ち消した後に床へ落ちると、もう崖を上がれない。助走が長いと棚の手前に落ちるので、
# 崖の上を短くして（x=16 から右は壁）、どこから跳んでも棚に届くようにしてある。左スイッチも崖の端に寄せた。
S['2-5'] = room(22, 12, block(12, 1, 20, 4) + block(16, 5, 20, 10) + block(1, 6, 10, 6) + [(2, 1, 'S'), (8, 1, '>'), (14, 5, '<'), (3, 7, 'G')])

# 2-6: 無重力。歩く道はトゲでふさがれていて、壁から壁へまっすぐ飛ぶ
S['2-6'] = room(20, 12, block(15, 6, 18, 6) + [(5, 1, 'S'), (3, 1, '^'), (14, 6, 'X'), (10, 10, 'X'), (18, 8, 'G')])

out = sys.argv[1]
for k, v in S.items():
    io.open(os.path.join(out, k + '.txt'), 'w', newline='\n').write(v)
    print(k); print(v); print()

always = lambda p: True
def gx(v): return lambda p: p.pos[0] >= v and p.gr
def lx(v): return lambda p: p.pos[0] <= v and p.gr
def on(n): return lambda p: p.gr and p.n == n
def gy(v): return lambda p: p.pos[1] >= v and p.gr

print('--- 2-4')
solve('2-4 left', S['2-4'], [(always, ('h', -1))])
solve('2-4 right only (should fail)', S['2-4'], [(always, ('h', 1))], maxt=8)

print('--- 2-5')
# 右へ歩いて > を踏み、崖を上がって < を踏む。左へ戻って崖の端から左へ走り跳び
for x0 in (13.5, 13.0, 12.6, 12.2):
    solve('2-5 jump left at x<=%.1f' % x0, S['2-5'], [
        (always, ('h', 1)),
        (lambda p: p.sec == [0.0, 0.0] and p.on, ('h', -1)),     # < で打ち消したら左へ
        (lambda p, x0=x0: p.sec == [0.0, 0.0] and p.on and p.pos[0] <= x0 and p.gr, ('jump', 0)),
    ], maxt=14)
solve('2-5 no cancel: jump left under diag (should fail)', S['2-5'].replace('<', ' '), [
    (always, ('h', 1)),
    (lambda p: p.pos[0] >= 15 and p.pos[1] > 4, ('h', -1)),
    (lambda p: p.pos[0] <= 12.6 and p.pos[1] > 4 and p.gr and p.h == -1, ('jump', 0)),
], maxt=10)
solve('2-5 no cancel: Q jump (should fail)', S['2-5'].replace('<', ' '), [
    (always, ('h', 1)),
    (lambda p: p.pos[0] >= 15 and p.pos[1] > 4, ('h', -1)),
    (lambda p: p.pos[0] <= 12.6 and p.pos[1] > 4 and p.gr and p.h == -1, ('jump', -1)),
], maxt=10)
solve('2-5 no switches (should fail)', S['2-5'].replace('<', ' ').replace('>', ' '), [(always, ('h', 1)), (gx(9.5), ('jump', 0))], maxt=6)

print('--- 2-6')
for y0 in (7.3, 8.0, 8.7):
    solve('2-6 fly from left wall y>=%.1f' % y0, S['2-6'], [
        (always, ('h', -1)),
        (lambda p, y0=y0: p.n == (1, 0) and p.pos[1] >= y0 and p.gr, ('h', 0)),
        (lambda p: p.h == 0 and p.gr and p.n == (1, 0), ('jump', 0)),
    ], maxt=14)
solve('2-6 walk around via ceiling (should die)', S['2-6'], [(always, ('h', -1))], maxt=20)
solve('2-6 walk right wall and ledge (should die)', S['2-6'], [(always, ('h', -1)), (lx(2.2), ('h', 1))], maxt=20)
solve('2-6 no switch (should fail)', S['2-6'].replace('^', ' '), [(always, ('h', -1))], maxt=6)
