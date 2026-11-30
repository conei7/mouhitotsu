# ワールド1（何もなし）の面を書き出し、解けること・詰まないこと・面ごとの狙いを確かめる
# 使い方: python tools/stage_check/world1.py Assets/Maps/World1
#
# ワールド1の決まり
# - 重力スイッチ・箱・ボタンは置かない。歩く・跳ぶ・落ちるだけで解く。
# - 空中では操作できないので、跳びの長さは「どこから跳ぶか」と「地形」で決まる。測った値は下のとおり。
#     同じ高さへ跳ぶ           6マス（越えられるトゲは4マスまで）
#     天井が3マス上にある      約4.2マス
#     天井が2マス上にある      約2.7マス（トゲは越えられない）
#     2〜3マス高い所から跳ぶ   約7マス（トゲを6マス越えられる）
#     歩いて落ちる             高さ2で2.5マス、高さ3で3マス、高さ5で約3.8マス先
# - 段は3マスまで上がれる。3マスの段は、壁から3マス以内で跳ぶ。4マスは上がれない。
# - 幅1マスの足場には乗れない。跳ぶと必ず通り過ぎる。
# - 落ちたら戻れない穴は作らない。穴にはトゲを置く。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search
from stage import World, P

stage.SPIKE_HALF = 0.3
results = []


def write(out, name, text):
    text = text.strip('\n')
    rows = text.split('\n')
    assert len(set(len(r) for r in rows)) == 1, (name, [len(r) for r in rows])
    io.open(os.path.join(out, name + '.txt'), 'w', newline='\n').write(text)
    print(text)
    return text


def check(name, text):
    """解けること、詰む状態が無いこと、部屋全体が映る大きさであること"""
    rows = text.split('\n')
    size = len(rows[0]) + len(rows)
    sol, nodes, status = search.search(text)
    total, dead, _ = search.dead_ends(text)
    ok = sol is not None and dead == 0 and size <= 36
    print('%-5s %dx%d (sum %d)  %s  dead ends=%d  %s' % (
        name, len(rows[0]), len(rows), size,
        'SOLVED ' + search.summarize(sol) if sol else 'NOT FOUND (%s)' % status, dead, 'ok' if ok else 'NG'))
    results.append(ok)


def play(name, text, policy, expect='CLEAR', maxt=30):
    """policy(p) が毎コマ (横の入力, 跳ぶか) を返す。結果が expect と同じかを見る"""
    p = P(World(text))
    while p.t < maxt and not p.dead and not p.won:
        h, jump = policy(p)
        p.h = h
        if jump and p.gr:
            p.jq = 0
        p.step()
    res = 'CLEAR' if p.won else ('DEAD' if p.dead else 'TIMEOUT')
    ok = res == expect
    print('    %-58s %-7s at (%.1f,%.1f)  %s' % (name, res, p.pos[0], p.pos[1], 'ok' if ok else 'NG (expected %s)' % expect))
    results.append(ok)


def window(name, text, lo, hi, good, at_least):
    """S から右へ歩き、x0 を越えたところで1回だけ跳ぶ。着地した場所が good なら成功。
    成功する x0 の幅（マス）を出す。幅が狭いほど、踏み切る場所を選ぶ面になる"""
    hits = []
    x0 = lo
    while x0 <= hi + 1e-9:
        p = P(World(text))
        jumped = False
        landed = None
        for _ in range(1500):
            p.h = 1
            if p.gr and not jumped and p.pos[0] >= x0:
                p.jq = 0; jumped = True
                p.step()
                continue
            was = p.gr
            p.step()
            if p.dead:
                break
            if jumped and p.gr and not was:
                landed = p.pos
                break
        if landed is not None and good(landed):
            hits.append(x0)
        x0 += 0.1
    width = (hits[-1] - hits[0] + 0.1) if hits else 0.0
    ok = width >= at_least - 1e-6
    print('    %-58s %.1f tiles (x0 %s)  %s' % (name, width, ('%.1f..%.1f' % (hits[0], hits[-1])) if hits else '-', 'ok' if ok else 'NG (under %.1f)' % at_least))
    results.append(ok)


right = lambda p: (1, False)
hold_and_jump = lambda p: (1, True)


def jump_once_at(x0):
    state = {'done': False}

    def policy(p):
        if p.gr and not state['done'] and p.pos[0] >= x0:
            state['done'] = True
            return (1, True)
        return (1, False)
    return policy


out = sys.argv[1]
os.makedirs(out, exist_ok=True)

# ---------------------------------------------------------------- 1-1 段を上がる
# 右へ歩いて、段を跳んで上がる。やられる場所は無い。
M1 = write(out, '1-1', '''
####################
#                  #
#                  #
#                  #
#                G #
#            #######
#            #######
#        ###########
#    ###############
# S  ###############
####################
''')
check('1-1', M1)
play('1-1 walk only (should not clear)', M1, right, expect='TIMEOUT', maxt=5)
play('1-1 hold right and keep jumping', M1, hold_and_jump)

# ---------------------------------------------------------------- 1-2 トゲを跳び越す
# トゲは2マス、次は3マス。触れるとすぐやり直しになることを覚える。
M2 = write(out, '1-2', '''
######################
#                    #
#                    #
#                    #
#                    #
#                    #
# S    XX     XXX  G #
######################
''')
check('1-2', M2)
play('1-2 walk only (should die)', M2, right, expect='DEAD', maxt=5)
window('1-2 first jump: takeoff window', M2, 2.0, 7.0, lambda q: 8.8 <= q[0] <= 13.2, 1.5)

# ---------------------------------------------------------------- 1-3 踏み切る場所で着地が決まる
# 2つめの島は2マスしかない。3マスの島の右寄りで跳ぶと、通り過ぎてトゲに落ちる。
M3 = write(out, '1-3', '''
#########################
#                       #
#                       #
#                       #
#                       #
#                       #
# S   XXX   XXX  XXX  G #
#########################
''')
check('1-3', M3)
M3_from_island = M3.replace('S', ' ').replace('XXX   XXX', 'XXXS  XXX', 1)
window('1-3 onto the 2-tile island: takeoff window', M3_from_island, 9.0, 11.4, lambda q: 14.8 <= q[0] <= 16.2, 1.0)
play('1-3 jump from the right end of the island (should die)', M3_from_island, jump_once_at(10.8), expect='DEAD', maxt=5)

# ---------------------------------------------------------------- 1-4 3マスの段
# 上がれる高さの上限。離れて跳ぶと壁に当たって落ちるだけで、やられはしない。
M4 = write(out, '1-4', '''
####################
#                  #
#                  #
#                G #
#            #######
#            #######
#            #######
#        ###########
#        ###########
#        ###########
#    ###############
#    ###############
# S  ###############
####################
''')
check('1-4', M4)
play('1-4 jump 1 tile after the start: too far from the wall', M4, jump_once_at(2.1), expect='TIMEOUT', maxt=4)
play('1-4 hold right and keep jumping', M4, hold_and_jump)

# ---------------------------------------------------------------- 1-5 高い所から遠くへ跳ぶ
# トゲは6マス。床からは越えられない。3マスの台へ上がり、その端から跳ぶと届く。
# 台を階段にはしない。段の奥行きが2マスだと、跳ぶたびに通り過ぎて乗れない。
M5 = write(out, '1-5', '''
########################
#                      #
#                      #
#                      #
#                      #
#     ###              #
#     ###              #
# S   ###XXXXXX     G  #
########################
''')
check('1-5', M5)
rows5 = M5.split(chr(10))
rows5[5] = '#                      #'; rows5[6] = '#                      #'
sol_low, _, _ = search.search(chr(10).join(rows5))
print('    %-58s %s' % ('1-5 with a 1-tile block (should not be solvable)', 'ok' if sol_low is None else 'NG'))
results.append(sol_low is None)
rows5 = M5.split(chr(10))
rows5[4] = '#     S                #'
M5_from_top = chr(10).join(rows5).replace('# S   ###', '#     ###')
window('1-5 leap from the block: takeoff window', M5_from_top, 6.0, 9.0, lambda q: q[0] >= 14.7 and q[1] < 1.5, 0.6)

# ---------------------------------------------------------------- 1-6 降り方を選ぶ
# 歩いて落ちると近くに、跳ぶと遠くに降りる。
# 1つめの崖は、歩いて落ちた先にトゲがある。2つめの台は、跳んだ先にトゲがある。
M6 = write(out, '1-6', '''
#########################
#                       #
#                       #
#S                      #
####                    #
####                    #
####                    #
####         ###        #
####   XX    ###  G  XXX#
#########################
''')
check('1-6', M6)
play('1-6 walk off the first cliff (should die)', M6, right, expect='DEAD', maxt=5)


def policy6(jump_second):
    def policy(p):
        on_block = p.gr and 1.5 < p.pos[1] < 3.5
        if p.gr and p.pos[1] > 4.5 and p.pos[0] >= 3.2:       # 崖のふちで跳ぶ
            return (1, True)
        if p.gr and p.pos[1] < 1.5 and 11.0 <= p.pos[0] <= 12.4:    # 台へ上がる
            return (1, True)
        if on_block and jump_second and p.pos[0] >= 15.2:     # 台のふちで跳ぶ
            return (1, True)
        return (1, False)
    return policy


play('1-6 intended: jump off the cliff, walk off the block', M6, policy6(False))
play('1-6 jump off the block too (should die)', M6, policy6(True), expect='DEAD', maxt=8)

# ---------------------------------------------------------------- 1-7 低い天井
# 天井が3マス上にあると、跳びは約4マスに縮む。トゲと島を4マスおきに並べる。
M7 = write(out, '1-7', '''
##########################
#        #################
#        #################
#        #################
#                        #
#                        #
# S  XX    XX  XX  XX  G #
##########################
''')
check('1-7', M7)
M7_open = '\n'.join(('#' + ' ' * 24 + '#') if 1 <= i <= 3 else r for i, r in enumerate(M7.split('\n')))
M7_open_island = M7_open.replace('S', ' ').replace('XX  XX  XX', 'XXS XX  XX', 1)
play('1-7 same islands without the ceiling (should die)', M7_open_island, jump_once_at(13.4), expect='DEAD', maxt=4)
M7_island = M7.replace('S', ' ').replace('XX  XX  XX', 'XXS XX  XX', 1)
window('1-7 hop under the ceiling: takeoff window', M7_island, 13.0, 14.4, lambda q: 16.8 <= q[0] <= 18.2, 0.8)

# ---------------------------------------------------------------- 1-8 塔を登る
# 3マスの段を左右に折り返して登る。落ちても下の段へ戻るだけ。
# いちばん上は4マスあるので、手前の1マスの段を足場にして、引き返してから跳ぶ。
M8 = write(out, '1-8', '''
################
#              #
#              #
# G            #
########       #
#              #
#              #
#         ######
#        #######
#              #
#              #
#######        #
#              #
#              #
#        #######
#              #
# S            #
################
''')
check('1-8', M8)
rows8 = M8.split('\n')
rows8[7] = '#              #'
sol_flat, _, _ = search.search('\n'.join(rows8))
print('    %-58s %s' % ('1-8 without the 1-tile step (should not be solvable)', 'ok' if sol_flat is None else 'NG'))
results.append(sol_flat is None)

# ---------------------------------------------------------------- 1-9 上を行って、下を戻る
# 上の道は6マスの跳び、下の道は天井が低くて4マスの跳び。右の端で下へ降りる。
M9 = write(out, '1-9', '''
########################
#                      #
#                      #
#                      #
# S   XXX   XXX        #
####################   #
#                      #
#                      #
# G  XX  XX  XX  XX    #
########################
''')
check('1-9', M9)
play('1-9 walk only (should die)', M9, right, expect='DEAD', maxt=4)

# ---------------------------------------------------------------- 1-10 まとめ
# 3マスの台の端から6マスのトゲを跳び、2マスの島に降りる。低い天井の下を短く跳んで、3マスの段を上がる。
M10 = write(out, '1-10', '''
##########################
#                        #
#                        #
#                        #
#                        #
#              #####   G #
#   ###               ####
#   ###               ####
#S  ###XXXXXX  XX     ####
##########################
''')
check('1-10', M10)
rows10 = M10.split('\n')
rows10[5] = '#   S          #####   G #'
rows10[8] = '#   ###XXXXXX  XX     ####'
M10_from_top = '\n'.join(rows10)
window('1-10 leap onto the 2-tile island: takeoff window', M10_from_top, 4.0, 7.4, lambda q: 12.8 <= q[0] <= 14.2 and q[1] < 1.5, 0.6)
play('1-10 leap late, past the edge (should die)', M10_from_top, jump_once_at(7.2), expect='DEAD', maxt=4)

# ---------------------------------------------------------------- 想定の道すじを通す
# 道すじは (向き, 立っている高さ, x) の並び。その高さの面に立ったら x へ歩いて寄り、x に着いたらその向きへ跳ぶ。
#('spam', 向き, 高さ) は、その高さに立つまで着地のたびに跳ぶ。
# 最後の数字は、跳び終えた後に歩く向き。
# 踏み切る場所を前後に0.15マスずらしても通ることを確かめる。Editor の自動操作も同じ道すじを使う。
ROUTES = {
    '1-1': ([('spam', 1, 5.9)], 1),
    '1-2': ([(1, 0.9, 4.5), (1, 0.9, 11.8)], 1),
    '1-3': ([(1, 0.9, 4.0), (1, 0.9, 9.6), (1, 0.9, 15.2)], 1),
    '1-4': ([('spam', 1, 9.9)], 1),
    '1-5': ([(1, 0.9, 4.5), (1, 3.9, 8.3)], 1),
    '1-6': ([(1, 5.9, 3.2), (1, 0.9, 11.2)], 1),
    '1-7': ([(1, 0.9, 3.5), (1, 0.9, 9.3), (1, 0.9, 13.3), (1, 0.9, 17.3)], 1),
    '1-8': ([(1, 0.9, 5.8), (-1, 3.9, 9.3), (1, 6.9, 6.2), (1, 9.9, 8.8), (-1, 10.9, 10.4)], -1),
    '1-9': ([(1, 4.9, 4.0), (1, 4.9, 9.6), (-1, 0.9, 19.8), (-1, 0.9, 15.7), (-1, 0.9, 11.7), (-1, 0.9, 7.7)], -1),
    '1-10': ([(1, 0.9, 2.5), (1, 3.9, 6.3), (1, 0.9, 13.3), (1, 0.9, 20.5)], 1),
}
MAPS = {'1-1': M1, '1-2': M2, '1-3': M3, '1-4': M4, '1-5': M5, '1-6': M6, '1-7': M7, '1-8': M8, '1-9': M9, '1-10': M10}


def follow(text, route, shift=0.0, maxt=40):
    wps, final = route
    p = P(World(text))
    i = 0
    side = 0        # 寄り始めたとき、x のどちら側にいたか
    while p.t < maxt and not p.dead and not p.won:
        if i >= len(wps):
            p.h = final
        elif wps[i][0] == 'spam':
            _, d, level = wps[i]
            p.h = d
            if p.gr:
                if abs(p.pos[1] - level) < 0.3:
                    i += 1
                else:
                    p.jq = 0
        else:
            d, level, x = wps[i]
            x += shift
            if not p.gr:
                pass                                  # 空中では入力を変えない
            elif abs(p.pos[1] - level) >= 0.3:
                # まだその高さにいない。前の向きのまま歩いて、崖から降りる（1-9 の右端）
                p.h = wps[i - 1][0] if i > 0 and wps[i - 1][0] != 'spam' else d
                side = 0
            else:
                # その高さに立った。x へ歩いて寄り、x を過ぎたところで跳ぶ
                now = 1 if p.pos[0] < x else -1
                if side == 0:
                    side = now
                if now != side or abs(p.pos[0] - x) < 0.05:
                    p.h = d
                    p.jq = 0
                    i += 1
                    side = 0
                else:
                    p.h = now
        p.step()
    return 'CLEAR' if p.won else ('DEAD' if p.dead else 'TIMEOUT'), p


print()
print('--- 想定の道すじ（踏み切りを -0.15 / 0 / +0.15 マスずらす）')
for name in sorted(ROUTES, key=lambda n: int(n.split('-')[1])):
    outcomes = []
    for shift in (-0.15, 0.0, 0.15):
        res, p = follow(MAPS[name], ROUTES[name], shift)
        outcomes.append('%s %.1fs' % (res, p.t) if res == 'CLEAR' else '%s at (%.1f,%.1f)' % (res, p.pos[0], p.pos[1]))
    good = all(o.startswith('CLEAR') for o in outcomes)
    print('%-5s %s  %s' % (name, ' | '.join(outcomes), 'ok' if good else 'NG'))
    results.append(good)

if len(sys.argv) > 2:      # 2つめの引数にファイル名を渡すと、Editor の自動操作が読む形で道すじを書き出す
    lines = []
    for name, (wps, final) in ROUTES.items():
        parts = []
        for wp in wps:
            if wp[0] == 'spam':
                parts.append('spam,%d,%.2f' % (wp[1], wp[2]))
            else:
                parts.append('jump,%d,%.2f,%.2f' % (wp[0], wp[1], wp[2]))
        lines.append(name + ';' + str(final) + ';' + ';'.join(parts))
    io.open(sys.argv[2], 'w', newline=chr(10)).write(chr(10).join(lines) + chr(10))

print()
print('ALL OK' if all(results) else 'SOMETHING FAILED')
