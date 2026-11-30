# ワールド7（箱とボタン）の面を書き出し、想定の解き方と抜け道を再生で確かめる
# 使い方: python tools/stage_check/world7.py Assets/Maps/World7
#
# ワールド7の決まり
# - 箱は重力のまま滑る。止まるのは壁・閉じた切り替え壁・プレイヤーに当たったときだけ。
# - 箱はトゲの上を通れる。天井の低い通路（床がトゲ）は、箱だけが通れる道になる。
# - ボタンと重力スイッチは、プレイヤーでも箱でも切り替わる。箱は通るたびに必ず切り替える。
# - 斜め重力の間は、プレイヤーが壁を歩いて上がれてしまう。箱を足場に使う面では、
#   通路の中の逆向きスイッチを箱に踏ませて、重力を元に戻してから箱を止める。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage
from stage import solve

stage.SPIKE_HALF = 0.3

always = lambda p: True
normal = lambda p: p.sec == [0.0, 0.0]
diagonal = lambda p: p.sec == [1.0, 0.0]
on_floor = lambda p: p.gr and p.n == (0, 1)
opened = lambda p: p.tog.get(0, False)


def write(out, name, text):
    text = text.strip('\n')
    io.open(os.path.join(out, name + '.txt'), 'w', newline='\n').write(text)
    print(text); print()
    return text


out = sys.argv[1]
os.makedirs(out, exist_ok=True)

# ---------------------------------------------------------------- 7-1 ボタンを踏むと壁が消える
# 右へ行くと同じ色の壁でふさがっている。左の端のボタンを踏むと開く。
# ボタンは壁ぎわに置く。通り抜けて戻ると2回踏んでしまうため。
M1 = write(out, '7-1', '''
######################
#             #      #
#             #      #
#             #      #
#             a      #
#             a      #
#0      S     a   G  #
######################''')
solve('7-1 intended: button, then right', M1, [(always, ('h', -1)), (opened, ('h', 1))], maxt=10)
solve('7-1 right only (should fail)', M1, [(always, ('h', 1))], maxt=5)
solve('7-1 jump at the wall (should fail)', M1, [(always, ('h', 1)), (lambda p: p.gr and p.pos[0] >= 12.5, ('jump', 0))], maxt=5)

# ---------------------------------------------------------------- 7-2 箱は重力のまま滑る
# 床の低い通路はトゲで、プレイヤーは通れない。右を足すと箱が滑って通り抜け、奥のボタンを押す。
# プレイヤーは通路の上へ跳び乗り、開いた壁を抜けてゴールへ。
M2 = write(out, '7-2', '''
######################
#                    #
#                    #
#               ######
#               a    #
#               a    #
#               a  G #
#           ##########
# S  >   B   XXXXXX 0#
######################''')
for x0 in (6.0, 7.0, 8.0, 9.0, 10.0):
    solve('7-2 jump onto the roof at x>=%.1f' % x0, M2, [
        (always, ('h', 1)),
        (lambda p, x0=x0: diagonal(p) and on_floor(p) and p.pos[0] >= x0, ('jump', 0)),
    ], maxt=12)
solve('7-2 walk into the tunnel (should die)', M2, [(always, ('h', 1))], maxt=6)

# ---------------------------------------------------------------- 7-3 箱に踏ませる
# ボタンを踏むと右の壁が開くが、手前の壁が閉まって閉じ込められる（同じ色の壁は入れ替わる）。
# ボタンを跳び越えて先へ進み、右スイッチで箱を滑らせて踏ませる。
M3 = write(out, '7-3', '''
######################
#         #      #   #
#         #      #   #
#         #      #   #
#         k      a   #
#         k      a   #
#B S   0  k   >  a G #
######################''')
for x0 in (2.5, 3.5, 4.6, 5.0, 5.4):
    solve('7-3 jump over the button at x>=%.1f' % x0, M3, [
        (always, ('h', 1)),
        (lambda p, x0=x0: on_floor(p) and p.pos[0] >= x0, ('jump', 0)),
    ], maxt=10)
solve('7-3 jump too late, touch the button on the way up (should fail)', M3, [
    (always, ('h', 1)),
    (lambda p: on_floor(p) and p.pos[0] >= 5.8, ('jump', 0)),
], maxt=10)
solve('7-3 walk over the button (should fail)', M3, [(always, ('h', 1))], maxt=6)

# ---------------------------------------------------------------- 7-4 箱を足場にする
# 崖は4マスで、跳んでも届かない。箱を崖の下へ寄せて足場にする。
# 右スイッチは左の段の上。箱は通路の中の左スイッチを踏んで重力を元に戻し、そのまま滑って崖の下で止まる。
# スイッチには跳びながら触れることになり、斜め重力の間だけ右へ流される。
# 流された先は床か通路の上で、トゲには落ちない（下の「どこから跳んでも」で確かめる）。
M4 = write(out, '7-4', '''
######################
#                    #
#                    #
#                  G #
#                 ####
#                 ####
#>    #####       ####
## SB  X<XX       ####
######################''')


def play(name, text, policy, maxt=30):
    # 手順を順番に並べる solve と違い、毎コマ「いまの状態ならこう動く」を決める。寄り道しても続きから進める
    w = stage.World(text); p = stage.P(w)
    while p.t < maxt and not p.dead and not p.won:
        policy(p)
        p.step()
    res = 'CLEAR' if p.won else ('DEAD' if p.dead else 'TIMEOUT')
    print('%-34s %s t=%.2f pos=(%.2f,%.2f)' % (name, res, p.t, p.pos[0], p.pos[1]))
    if res != 'CLEAR':
        for l in p.log[-8:]: print('    ', l)
    return res


low = lambda p: on_floor(p) and p.pos[1] < 1.5            # 床の高さに立っている
box_right = lambda p: p.boxes and p.boxes[0][0] > 16.5    # 箱が崖の下に着いた
on_right_box = lambda p: on_floor(p) and 1.7 < p.pos[1] < 2.1 and p.pos[0] > 16.5


def climb(p, roof_from=3.0):
    # 右へ進む。通路の手前では上へ跳び乗り、箱に突き当たったら箱へ、箱の上からは崖へ跳ぶ
    p.h = 1
    if low(p) and roof_from <= p.pos[0] < 5.3: p.jq = 0
    if low(p) and p.pos[0] > 16.0: p.jq = 0
    if on_right_box(p): p.jq = 0


def policy4(jump_x):
    def policy(p):
        if not p.on:                       # まだ右スイッチを踏んでいない。左の段へ
            p.h = -1
            if low(p) and p.pos[0] <= jump_x: p.jq = 0
        elif not (normal(p) and box_right(p)):
            p.h = 0                        # 箱が止まるまで待つ
        else:
            climb(p)
    return policy


for jx in (2.0, 2.3, 2.6, 2.9):
    play('7-4 intended, jump to the switch at x<=%.1f' % jx, M4, policy4(jx), maxt=20)


def no_switch(p):
    climb(p)


play('7-4 no switch: over the box, jump at the cliff (should fail)', M4, no_switch, maxt=10)


# ---------------------------------------------------------------- 7-5 先に箱の道を開ける
# 通路の出口が壁でふさがっている。箱を先に送ると通路の中で止まってしまう。
# 先に奥のボタンで壁を開け、戻って箱を送る。順番を間違えても、右スイッチを踏み直せば箱は戻る。
M5 = write(out, '7-5', '''
######################
#                    #
#                    #
#                  G #
#                 ####
#                 ####
#>    #####       ####
## SB  X<Xa  0    ####
######################''')


def policy5(p):
    if not opened(p) and not p.on:         # まず右へ。箱を跳び越えて通路の上を渡り、奥のボタンを踏む
        p.h = 1
        if low(p) and 3.0 <= p.pos[0] < 5.3: p.jq = 0
    elif not p.on:                         # 壁が開いた。左の段のスイッチへ戻る
        p.h = -1
        if low(p) and 11.2 < p.pos[0] <= 12.5: p.jq = 0      # 右から通路の上へ
        if low(p) and p.pos[0] <= 2.0: p.jq = 0              # 段の上へ
    elif not (normal(p) and box_right(p)):
        p.h = 0
    else:
        climb(p)


play('7-5 intended: open the gate, then send the box', M5, policy5, maxt=30)


def box_first(p):
    # 先に箱を送る。箱は閉じた壁の前で止まり、足場にならない
    if not p.on:
        p.h = -1
        if low(p) and p.pos[0] <= 2.0: p.jq = 0
    elif not normal(p):
        p.h = 0
    else:
        p.h = 1
        if low(p) and 3.0 <= p.pos[0] < 5.3: p.jq = 0
        if low(p) and p.pos[0] > 17.0: p.jq = 0


play('7-5 box first, then straight to the cliff (should fail)', M5, box_first, maxt=14)


# ---------------------------------------------------------------- 7-6 まとめ
# 箱は初めから左の高い段の足場になっている。段の上の右スイッチを踏むと、あとは箱がひとりで全部やる。
# 通路の中で左スイッチを踏んで重力を戻し、ボタンを押してゴールの扉を開け、崖の下で止まって足場になる。
# スイッチは壁ぎわ。段に乗ってから左へ進まないと触れない。
M6 = write(out, '7-6', '''
######################
#                  # #
#                  a #
#>                 aG#
###               ####
###               ####
###   ######      ####
###BS  X<X0X      ####
######################''')
on_left_box = lambda p: on_floor(p) and 1.7 < p.pos[1] < 2.1 and p.pos[0] < 3.6


def policy6(jump_x):
    def policy(p):
        if not p.on:                       # 箱に乗り、段の上のスイッチへ
            p.h = -1
            if low(p) and p.pos[0] <= jump_x: p.jq = 0
            if on_left_box(p): p.jq = 0
        elif not (normal(p) and box_right(p)):
            p.h = 0
        else:
            climb(p)
    return policy


for jx in (4.0, 3.95, 3.9):
    play('7-6 intended, jump to the box at x<=%.1f' % jx, M6, policy6(jx), maxt=30)


def no_box(p):
    p.h = -1
    if low(p) and p.pos[0] <= 3.0: p.jq = 0


play('7-6 no box: jump at the left ledge (should fail)', M6.replace('B', ' '), no_box, maxt=6)
play('7-6 go right first (should fail)', M6, lambda p: climb(p, 4.5), maxt=10)
