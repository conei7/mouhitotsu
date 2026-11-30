# ワールド2の後半（2-7〜2-10）を書き出し、想定の解き方を再生し、全部の手順について決まりを確かめる
# 使い方: python tools/stage_check/world2_7to10.py Assets/Maps/World2
#
# 後半の決まり
# - 右スイッチは通路の屋根の上に置く。歩いて踏むので、踏んだときに流されない（2-4〜2-6 は跳びながら触れていた）。
# - 右スイッチをもう一度踏むと右が消え、通路の中の左スイッチだけが残る。重力が左へ傾き、箱が帰ってくる。
#   箱は帰り道でも左スイッチを踏むので、重力は元に戻る。3回目に踏めば、箱はまた右へ行く。
# - 箱は止まっているプレイヤーにも当たって止まる。途中で止めてしまっても、踏み直せば呼び戻せる。
# - 箱は通路の中で4マス加速してから左スイッチを踏む。出てくる速さは歩きの2倍あまりで、先回りして待つことはできない。
#   遅いと、プレイヤーが先に崖へ着いて箱を体で止めてしまい、箱と崖の間にすき間が残る。
# - 箱がくぐる出入口は高さ2マス。箱が中で止まっても、上を乗り越えて戻れる。
# - 部屋全体が映るのは、幅と高さの合計が36マスまで。それより大きいとカメラがプレイヤーを追い、仕掛けの全体が見えなくなる。
# - 2-8 からは、右スイッチの奥も壁にする。踏んだら引き返すしかないので、1回の出入りで1回だけ切り替わる。
#   奥が通れると、行き止まりまで歩いて戻るだけで2回踏んでしまい、送った箱が帰ってくる。
# - 右スイッチの真上に壁を1マス置く。スイッチの範囲では高く跳べないので、跳びながら触れて右へ飛ばされることがない。
# - 箱を落とすボタンは、下の箱に乗らないと届かない高さに置く。先に落としてしまう失敗を、うっかりでは起こさない。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search

stage.SPIKE_HALF = 0.3

on_floor = lambda p: p.gr and p.n == (0, 1)
low = lambda p: on_floor(p) and p.pos[1] < 1.5              # いちばん下の床に立っている
at_height = lambda p, y: on_floor(p) and abs(p.pos[1] - y) < 0.15
normal = lambda p: p.sec == [0.0, 0.0]


def write(out, name, text):
    text = text.strip('\n')
    assert len(set(len(r) for r in text.split('\n'))) == 1, name + ': 行の長さが揃っていない'
    io.open(os.path.join(out, name + '.txt'), 'w', newline='\n').write(text)
    print(text); print()
    return text


def play(name, text, policy, maxt=60, expect='CLEAR'):
    """毎コマ policy(p, s) を呼んで動かす。s は方針が自由に使う覚え書き（s['phase'] など）"""
    w = stage.World(text); p = stage.P(w); s = {'phase': 0, 'mark': 0.0}
    while p.t < maxt and not p.dead and not p.won:
        policy(p, s)
        p.step()
    res = 'CLEAR' if p.won else ('DEAD' if p.dead else 'TIMEOUT')
    flag = '' if res == expect else '   <-- 想定と違う'
    print('%-52s %s t=%.2f pos=(%.2f,%.2f) phase=%s%s' % (name, res, p.t, p.pos[0], p.pos[1], s['phase'], flag))
    if res != expect:
        for l in p.log[-10:]: print('    ', l)
    return res == expect


def go(s, phase, p):
    s['phase'] = phase; s['mark'] = p.t


def still(p, i, x):
    """i 番目の箱が x の近くで止まっているか"""
    return abs(p.boxes[i][0] - x) < 0.3 and abs(p.bv[i][0]) < 1e-6 and abs(p.bv[i][1]) < 1e-6


results = []
out = sys.argv[1]
os.makedirs(out, exist_ok=True)

# ---------------------------------------------------------------- 2-7 箱を呼び戻す
# ゴールは左の崖の上。箱を崖の下へ寄せたいが、スイッチは右向きしかない。
# 1回踏むと箱は右の通路の奥へ行く。もう1回踏むと箱が帰ってきて、元の場所を通り過ぎ、崖の下で止まる。
M7 = write(out, '2-7', '''
##########################
#                        #
#                        #
#G                       #
###               #      #
###               >      #
###           ############
###  S      B    X  X<XX #
##########################''')
SW7 = (18, 3)


def policy7(keep_right=False, turn_at=20.5):
    def policy(p, s):
        ph = s['phase']
        if ph == 0:                                  # 屋根へ跳び乗り、スイッチを踏む
            p.h = 1
            if low(p) and 9.0 <= p.pos[0] < 11.0: p.jq = 0
            if p.on.get(SW7): go(s, 1, p)
        elif ph == 1:                                # 通り過ぎて、1秒待つ
            p.h = 1 if (keep_right or p.pos[0] < turn_at) else 0
            if p.t - s['mark'] > 1.3 and still(p, 0, 24.0): go(s, 2, p)
        elif ph == 2:                                # 戻ってもう一度踏む
            p.h = -1
            if not p.on.get(SW7): go(s, 3, p)
        else:                                        # 左へ。屋根から降り、崖の下の箱に乗って崖へ
            p.h = -1
            if low(p) and p.pos[0] <= 4.2: p.jq = 0
            if at_height(p, 1.9) and p.pos[0] < 3.7: p.jq = 0
    return policy


results.append(play('2-7 intended: touch twice, climb the box', M7, policy7()))
results.append(play('2-7 keep walking right after the first touch', M7, policy7(keep_right=True)))
results.append(play('2-7 turn back at once (waits out the cooldown)', M7, policy7(turn_at=19.2)))


def once7(p, s):
    # 1回しか踏まない。箱は右の奥に行ったきりで、崖は上がれない
    if s['phase'] == 0:
        p.h = 1
        if low(p) and 9.0 <= p.pos[0] < 11.0: p.jq = 0
        if p.on.get(SW7) and p.pos[0] > 20.5: go(s, 1, p)
    else:
        p.h = -1
        if low(p) and p.pos[0] <= 4.2: p.jq = 0


results.append(play('2-7 touch once only (should fail)', M7, once7, maxt=12, expect='TIMEOUT'))

# ---------------------------------------------------------------- 2-8 箱で上がって、箱の道を開ける
# 箱を送ると、出入口をふさぐ壁の前で止まる。その箱に乗って壁の上のくぼみへ上がり、ボタンで出入口を開ける。
# 開けても箱は動かない。スイッチを踏み直して呼び戻し、もう一度送ると、箱は出入口を抜けて崖の下まで行く。
M8 = write(out, '2-8', '''
##########################
#                  #     #
#                  #     #
#                 0#    G#
#     #          ###   ###
######>          ###   ###
###########      a     ###
#B XXX<XXXX  S   a     ###
##########################''')
SW8 = (6, 3)


def left_part(p, s, gate_x, base_x, after):
    """2-8 と 2-10 の前半。箱を壁の前へ送り、くぼみのボタンを押し、呼び戻してもう一度送る。終わったら after の段階へ"""
    ph = s['phase']
    if ph == 0:                                      # 左へ跳んで屋根に乗り、スイッチを踏む
        p.h = -1
        if low(p): p.jq = 0
        if p.on.get(SW8): go(s, 1, p)
    elif ph == 1:                                    # スイッチの奥は壁。そこで止まり、箱が壁の前で止まるまで待つ
        p.h = 0
        if still(p, s['box'], gate_x - 1): go(s, 2, p)
    elif ph == 2:                                    # 右へ。箱に乗り、くぼみへ上がってボタンを押す
        p.h = 1
        if low(p) and p.pos[0] >= gate_x - 2.1: p.jq = 0
        if at_height(p, 1.9) and p.pos[0] > gate_x - 1.8: p.jq = 0
        if p.tog.get(0): go(s, 3, p)
    elif ph == 3:                                    # 左へ戻り、屋根のスイッチを踏み直す（箱が帰る）。屋根の下の端はトゲなので、手前で跳ぶ
        p.h = -1
        if low(p) and 11.3 <= p.pos[0] <= 13.5: p.jq = 0
        if not p.on.get(SW8): go(s, 4, p)
    elif ph == 4:                                    # 右へ離れて1秒待ち、もう一度踏む（箱がまた行く）
        if p.t - s['mark'] < 1.2: p.h = 1 if p.pos[0] < 7.6 else 0
        else: p.h = -1
        if p.on.get(SW8): go(s, 5, p)
    elif ph == 5:                                    # 箱が崖の下で止まるまで待つ
        p.h = 1 if p.pos[0] < 8.5 else 0
        if still(p, s['box'], base_x): go(s, after, p)


def policy8(p, s):
    s.setdefault('box', 0)
    if s['phase'] < 6:
        left_part(p, s, 17, 22, 6)
    else:                                            # 出入口をくぐり、崖の下の箱に乗って崖へ
        p.h = 1
        if low(p) and p.pos[0] >= 20.9: p.jq = 0
        if at_height(p, 1.9) and p.pos[0] > 21.3: p.jq = 0


results.append(play('2-8 intended: climb, open, recall, send again', M8, policy8))


def no_button8(p, s):
    # ボタンを押さずに呼び戻して送り直す。箱はまた壁の前で止まる
    s.setdefault('box', 0)
    ph = s['phase']
    if ph < 2: left_part(p, s, 17, 22, 6)
    elif ph == 2: go(s, 3, p)
    elif ph in (3, 4):
        left_part(p, s, 17, 22, 6)
    else:
        p.h = 1


results.append(play('2-8 recall without the button (should fail)', M8, no_button8, maxt=25, expect='TIMEOUT'))

# ---------------------------------------------------------------- 2-9 箱を重ねる
# 崖は5マス。箱1個では届かない。崖の下の真上に、もう1個の箱が壁に乗っている。
# 下の箱に乗って左へ跳ぶと、宙のボタンに届く。壁が開いて上の箱が落ち、下の箱に重なる。
# ボタンは床からは届かない高さ。下の箱が来る前に落としてしまうことは、うっかりでは起きない。
M9 = write(out, '2-9', '''
##########################
#                   #B#  #
#                   #a#  #
#                       G#
#                 0   ####
#     #               ####
######>               ####
###########           ####
#B XXX<XXXX  S        ####
##########################''')


def stack_part(p, s, base_x, first):
    """崖の下の箱に乗り、左へ跳んでボタンを押し、重なった箱に乗って崖へ。first はこの部分の最初の段階の番号"""
    ph = s['phase'] - first
    if ph == 0:                                      # 崖の下の箱に乗る
        p.h = 1
        if low(p) and p.pos[0] >= base_x - 1.1: p.jq = 0
        if at_height(p, 1.9) and p.pos[0] > base_x - 0.7: go(s, first + 1, p)
    elif ph == 1:                                    # 左へ跳んで、宙のボタンに触れる
        p.h = -1
        if at_height(p, 1.9): p.jq = 0
        if p.tog.get(s['drop']): go(s, first + 2, p)
    elif ph == 2:                                    # 床に降りたら右へ戻り、重なった箱へ跳び乗って崖へ
        p.h = 1 if p.gr else p.h
        if low(p) and p.pos[0] >= base_x - 1.1: p.jq = 0
        if at_height(p, 2.9) and p.pos[0] > base_x - 0.7: p.jq = 0


def policy9(run_ahead=False):
    def policy(p, s):
        s['drop'] = 0
        ph = s['phase']
        if ph == 0:
            p.h = -1
            if low(p): p.jq = 0
            if p.on.get(SW8): go(s, 1, p)
        elif ph == 1:
            if run_ahead:                            # 踏んですぐ屋根から右へ跳び、箱の前を走る。箱が追いついて体に当たり、途中で止まる
                p.h = 1
                if at_height(p, 2.9): p.jq = 0
                if p.t - s['mark'] > 1.0 and abs(p.bv[1][0]) < 1e-6:
                    go(s, 2 if still(p, 1, 21.0) else 5, p)
            else:
                p.h = 0
                if still(p, 1, 21.0): go(s, 2, p)
        elif ph == 5:                                # 箱は床の途中で止まった。左へ跳んで箱を越える
            p.h = -1
            if low(p): p.jq = 0
            if not p.gr: go(s, 6, p)
        elif ph == 6:                                # 屋根へ戻って呼び戻す
            p.h = -1
            if low(p) and 11.3 <= p.pos[0] <= 13.5: p.jq = 0
            if not p.on.get(SW8): go(s, 7, p)
        elif ph == 7:                                # 右へ離れて1秒待ち、もう一度踏む
            if p.t - s['mark'] < 1.2: p.h = 1 if p.pos[0] < 7.6 else 0
            else: p.h = -1
            if p.on.get(SW8): go(s, 8, p)
        elif ph == 8:                                # 今度は屋根の上で待つ
            p.h = 0
            if still(p, 1, 21.0): go(s, 9, p)
        elif ph >= 9:
            stack_part(p, s, 21.0, 9)
        else:
            stack_part(p, s, 21.0, 2)
    return policy


results.append(play('2-9 intended: send, climb, hit the button, climb', M9, policy9()))
results.append(play('2-9 run ahead, the box stops halfway, send it again', M9, policy9(run_ahead=True)))


def one_box9(p, s):
    # 箱1個で崖に跳ぶ。届かない
    ph = s['phase']
    if ph == 0:
        p.h = -1
        if low(p): p.jq = 0
        if p.on.get(SW8): go(s, 1, p)
    elif ph == 1:
        p.h = 0
        if still(p, 1, 21.0): go(s, 2, p)
    else:
        p.h = 1
        if low(p) and p.pos[0] >= 19.9: p.jq = 0
        if at_height(p, 1.9) and p.pos[0] > 20.3: p.jq = 0


results.append(play('2-9 one box only (should fail)', M9, one_box9, maxt=14, expect='TIMEOUT'))

# ---------------------------------------------------------------- 2-10 まとめ
# 2-8 の出入口と 2-9 の重ねる箱を続けて使う。
# 箱を壁の前へ送る → 箱に乗ってくぼみのボタンで出入口を開ける → 呼び戻して送り直す →
# 出入口をくぐり、崖の下の箱に乗って宙のボタンを押す → 重なった箱から崖へ。
M10 = write(out, '2-10', '''
##########################
#                  # #B# #
#                  # #b# #
#                  #    G#
#                 0#1  ###
#     #          ###   ###
######>          ###   ###
###########      a     ###
#B XXX<XXXX  S   a     ###
##########################''')


def policy10(p, s):
    s['box'] = 1; s['drop'] = 1
    if s['phase'] < 6:
        left_part(p, s, 17, 22, 6)
    else:
        stack_part(p, s, 22.0, 6)


results.append(play('2-10 intended', M10, policy10, maxt=90))


# ---------------------------------------------------------------- 全部の手順について確かめる
def box_at(p, i, x, y, tol=1.2):
    return abs(p.boxes[i][0] - x) < tol and abs(p.boxes[i][1] - y) < 0.3


def check_all(name, text, rules):
    """届く状態と手を全部調べ、rules の決まりを破る手が無いことを確かめる。rules: [(説明, 関数(p, q) -> 破っていたら True)]"""
    moves = search.explore(text)
    wins = sum(1 for p, a, q in moves if q.won)
    line = '%-6s moves=%d wins=%d' % (name, len(moves), wins)
    ok = wins > 0
    for label, broken in rules:
        bad = [(p, a, q) for p, a, q in moves if broken(p, q)]
        line += '  [%s: %s]' % (label, 'ok' if not bad else 'NG %d' % len(bad))
        if bad:
            ok = False
            p, a, q = bad[0]
            print('    NG', label, 'player (%.1f,%.1f) %s boxes %s -> %s' % (p.pos[0], p.pos[1], a, p.boxes, q.boxes))
    print(line)
    return ok


pressed = lambda ch: (lambda p, q: not p.tog.get(ch) and q.tog.get(ch, False))

# 2-7: ゴールするとき、箱は必ず崖の下にある
results.append(check_all('2-7', M7, [
    ('win needs the box at the cliff', lambda p, q: q.won and not box_at(p, 0, 3, 1)),
]))
# 2-8: ボタンを押すとき箱は通路の外（送った後）。ゴールするとき箱は崖の下
# 箱を体で止めて、壁の手前の箱からくぼみへ跳ぶ手もある。それでも送る・押す・呼び戻す・送り直すは要る
results.append(check_all('2-8', M8, [
    ('button needs the box out of the tunnel', lambda p, q: pressed(0)(p, q) and p.boxes[0][0] < 10),
    ('win needs the box at the cliff', lambda p, q: q.won and not box_at(p, 0, 22, 1)),
]))
# 2-9: ゴールするとき、箱は崖の下で重なっている（箱の番号は上の段が 0）
results.append(check_all('2-9', M9, [
    ('win needs the stack', lambda p, q: q.won and not (box_at(p, 1, 21, 1) and box_at(p, 0, 21, 2))),
]))
# 2-10: 出入口のボタンは箱を送った後。箱を落とすボタンは、下の箱が出入口を抜けた後。ゴールは上の箱を落とした後
# 重ねた後に呼び戻すと、2個の箱が左スイッチを続けて踏み、重力が左へ傾いたままになる。
# そうなると台の右の壁を歩いて上がり、崖へ跳べる。重ねた後でしか起きないので、近道にはならない
results.append(check_all('2-10', M10, [
    ('doorway button needs the box out of the tunnel', lambda p, q: pressed(0)(p, q) and p.boxes[1][0] < 10),
    ('drop button needs the box past the doorway', lambda p, q: pressed(1)(p, q) and p.boxes[0][1] > 7 and p.boxes[1][0] < 19.5),
    ('win needs the upper box dropped', lambda p, q: q.won and p.boxes[0][1] > 7),
]))

# 詰む状態の数
for name, text in (('2-7', M7), ('2-8', M8), ('2-9', M9), ('2-10', M10)):
    total, dead, ex = search.dead_ends(text)
    print('%-6s states=%d dead ends=%d' % (name, total, dead))

print()
print('ALL OK' if all(results) else 'SOMETHING FAILED')
