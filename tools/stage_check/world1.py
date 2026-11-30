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
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search
from stagekit import Canvas, rising, write, check, play, window, right, hold_and_jump, jump_once_at, expect_unsolvable, run_routes, finish, results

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

# ---------------------------------------------------------------- 1-4 高い所から遠くへ跳ぶ
# トゲは6マス。床からは越えられない。3マスの台へ上がり、その端から跳ぶと届く。
# 台を階段にはしない。段の奥行きが2マスだと、跳ぶたびに通り過ぎて乗れない。
M4 = write(out, '1-4', '''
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
check('1-4', M4)
rows4 = M4.split(chr(10))
rows4[5] = '#                      #'; rows4[6] = '#                      #'
sol_low, _, _ = search.search(chr(10).join(rows4))
print('    %-58s %s' % ('1-4 with a 1-tile block (should not be solvable)', 'ok' if sol_low is None else 'NG'))
results.append(sol_low is None)
rows4 = M4.split(chr(10))
rows4[4] = '#     S                #'
M4_from_top = chr(10).join(rows4).replace('# S   ###', '#     ###')
window('1-4 leap from the block: takeoff window', M4_from_top, 6.0, 9.0, lambda q: q[0] >= 14.7 and q[1] < 1.5, 0.6)

# ---------------------------------------------------------------- 1-5 降り方を選ぶ
# 歩いて落ちると近くに、跳ぶと遠くに降りる。
# 1つめの崖は、歩いて落ちた先にトゲがある。2つめの台は、跳んだ先にトゲがある。
M5 = write(out, '1-5', '''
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
check('1-5', M5)
play('1-5 walk off the first cliff (should die)', M5, right, expect='DEAD', maxt=5)


def policy5(jump_second):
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


play('1-5 intended: jump off the cliff, walk off the block', M5, policy5(False))
play('1-5 jump off the block too (should die)', M5, policy5(True), expect='DEAD', maxt=8)

# ---------------------------------------------------------------- 1-6 低い天井
# 天井が3マス上にあると、跳びは約4マスに縮む。トゲと島を4マスおきに並べる。
M6 = write(out, '1-6', '''
##########################
#        #################
#        #################
#        #################
#                        #
#                        #
# S  XX    XX  XX  XX  G #
##########################
''')
check('1-6', M6)
M6_open = '\n'.join(('#' + ' ' * 24 + '#') if 1 <= i <= 3 else r for i, r in enumerate(M6.split('\n')))
M6_open_island = M6_open.replace('S', ' ').replace('XX  XX  XX', 'XXS XX  XX', 1)
play('1-6 same islands without the ceiling (should die)', M6_open_island, jump_once_at(13.4), expect='DEAD', maxt=4)
M6_island = M6.replace('S', ' ').replace('XX  XX  XX', 'XXS XX  XX', 1)
window('1-6 hop under the ceiling: takeoff window', M6_island, 13.0, 14.4, lambda q: 16.8 <= q[0] <= 18.2, 0.8)

# ---------------------------------------------------------------- 1-7 壁で止まる
# 跳んでいる途中で壁に当たると、まっすぐ下へ落ちる。
# 幅1マスのすき間には跳んで降りられないが、壁に当てれば降りられる。
# 1つめは台の手前の1マス。2つめは、上から下がっている壁の手前の1マス。
M7 = write(out, '1-7', '''
##########################
#                        #
#               #        #
#               #        #
#               #        #
#       ###     #        #
#       ###              #
# S XXX ###XXXX   XXX  G #
##########################
''')
check('1-7', M7, margin=True)
play('1-7 walk only (should die)', M7, right, expect='DEAD', maxt=5)

# ---------------------------------------------------------------- 1-8 塔
# 一画面に入らない初めての面。カメラが追う。3マスの段を折り返して登る。
# 落ちても下の段へ戻るだけで、やられはしない。上の段ほど、落ちたときに戻る道が長い。
# 途中の段にはトゲがある。段の端から跳ぶと、反対の端を通り過ぎて落ちる。
c = Canvas(20, 31)
c.put(30, 2, 'S').put(30, 7, 'XXX')
c.span(28, 13, 19)
c.span(25, 0, 10)
c.span(22, 7, 12)
c.span(19, 15, 19)
c.span(16, 4, 12).put(15, 8, 'XX')
c.span(13, 0, 2)
# 上の半分。いちばん上で、同じ高さの足場へ5マスの空きを跳ぶ。端に寄りすぎると届かず、下の段へ落ちる
c.span(10, 4, 9)
c.span(7, 12, 16)
c.span(4, 17, 19)
c.span(4, 3, 11).put(3, 6, 'XX').put(3, 3, 'G')
M8 = write(out, '1-8', c.text())
check('1-8', M8, wide=True, margin=True)

# ---------------------------------------------------------------- 1-9 行って戻る
# 三段の道を、右へ・左へ・右へと進む。
# 上の道: 2マスの島へ降りる。踏み切る場所で着地が決まる（1-3）。
# 中の道: 天井が低く、跳びは約4マスに縮む（1-6）。3マスの島から、次のトゲを越えられる場所を選んで跳ぶ。
# 下の道: 2マスの台から5マスのトゲを越え（1-4）、台の手前の1マスへ壁に当てて降りる（1-7）。
c = Canvas(44, 15)
c.span(4, 0, 39)
c.put(3, 1, 'S')
c.put(3, 6, 'XXX').put(3, 11, 'XXX').put(3, 18, 'XXX').put(3, 25, 'XXX').put(3, 30, 'XX')
c.span(8, 4, 43)
c.put(7, 34, 'XX').put(7, 30, 'XX').put(7, 26, 'XX').put(7, 20, 'XX').put(7, 15, 'XX').put(7, 10, 'XX')
c.box(13, 14, 6, 8)
c.put(14, 9, 'XXXXX')
c.put(14, 19, 'XXX')
c.box(12, 14, 23, 25)
c.put(14, 26, 'XX')
c.put(14, 41, 'G')
M9 = write(out, '1-9', c.text())
check('1-9', M9, wide=True, margin=True)

# ---------------------------------------------------------------- 1-10 まとめ
# 3マスの段を上がり、台の端から6マスのトゲを越えて2マスの島へ降りる。ここがいちばん難しい。
# 低い天井の下を短く跳ぶ。壁に当てて1マスのすき間へ降り、柱へ上がる。
# 柱からは歩いて落ちる。跳ぶとトゲに届いてしまう（1-5）。
# 最後は段を上がり、宙の足場へ跳び移って折り返す。落ちても段を上がり直すだけ。
c = Canvas(84, 14)
c.put(13, 1, 'S')
c.box(11, 13, 8, 14)
c.put(13, 15, 'XXXXXX')
c.box(7, 10, 23, 35)
c.put(13, 23, 'XX').put(13, 27, 'XX').put(13, 31, 'XX')
c.put(13, 37, 'XXX')
c.box(11, 13, 41, 43)
c.put(13, 44, 'XX').put(13, 48, 'XXXX')
# 2マスの島を2つ続けて渡る。1つめに降りた場所で、2つめへの踏み切りが決まる（1-3）
c.put(13, 55, 'XXX').put(13, 60, 'XXX').put(13, 65, 'XXX')
c.box(11, 13, 75, 83)
c.span(8, 69, 73)
c.span(5, 63, 66)
c.put(4, 64, 'G')
M10 = write(out, '1-10', c.text())
check('1-10', M10, wide=True, margin=True)

# ---------------------------------------------------------------- 後ろの面ほど長い
rising(['1-7', '1-8', '1-9', '1-10'], [1, 1, 1, 1])

# ---------------------------------------------------------------- 想定の道すじを通す
# 道すじは (向き, 立っている高さ, x) の並び。その高さの面に立ったら x へ歩いて寄り、x に着いたらその向きへ跳ぶ。
#('spam', 向き, 高さ) は、その高さに立つまで着地のたびに跳ぶ。
# 最後の数字は、跳び終えた後に歩く向き。
# 踏み切る場所を前後に0.15マスずらしても通ることを確かめる。Editor の自動操作も同じ道すじを使う。
# 1-7 から後ろは、自動探索の手順をそのまま再生して確かめる（3つめの引数に書き出す先を渡す）。
ROUTES = {
    '1-1': ([('spam', 1, 5.9)], 1),
    '1-2': ([(1, 0.9, 4.5), (1, 0.9, 11.8)], 1),
    '1-3': ([(1, 0.9, 4.0), (1, 0.9, 9.6), (1, 0.9, 15.2)], 1),
    '1-4': ([(1, 0.9, 4.5), (1, 3.9, 8.3)], 1),
    '1-5': ([(1, 5.9, 3.2), (1, 0.9, 11.2)], 1),
    '1-6': ([(1, 0.9, 3.5), (1, 0.9, 9.3), (1, 0.9, 13.3), (1, 0.9, 17.3)], 1),
}
MAPS = {'1-1': M1, '1-2': M2, '1-3': M3, '1-4': M4, '1-5': M5, '1-6': M6}

run_routes(ROUTES, MAPS, sys.argv[2] if len(sys.argv) > 2 else None)
if len(sys.argv) > 3:
    import replay
    replay.export({'1-7': M7, '1-8': M8, '1-9': M9, '1-10': M10}, sys.argv[3])
finish()
