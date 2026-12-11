# ---------------------------------------------------------------- d4-9 箱が入れた < を残すため、帰り道の門を閉めてから > を切る（17番め。ファイル 4-9 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「塔を上ったら、箱に重力を戻してもらう」。
#   レビューで「出てきた順に押すだけの一本道」と言われた。前は > で塔を上り、天井の 0 で箱を流せば終わりだった。
# 形: 一画面（19x14）。右に塔、塔の下を箱のトンネルが通る。左に G へ上る幅2の縦の通路。まん中の上は柱でふさぐ。
#     トンネルは左から、箱・a（0 で開く）・m（2 で閉じる）・<・l（1 で閉じる）・行き止まり。
#     塔の上の部屋の右の端の床に 0、その真上の天井に 2、部屋の左の宙に 1。S の右の宙に >。
# 気づく: G は左の壁の上にある。左の壁を歩いて上がるには、< だけが入っていなければならない。< は箱しか踏めない。
#         箱が < を踏むと > と打ち消して平らになる。そこで > を切れば左へ傾く。
# 選ぶ: > を切る前に、箱の帰り道を閉じるか。閉じるなら 1 と 2 のどちらで、いつ閉じるか。
#       左へ傾くと箱も左へ滑り、< を踏み直して切ってしまう。< より奥の l を、箱が通り過ぎてから閉じる。
# やる: 跳んで > に触れ、右に傾いて塔の左の面を上る。上の部屋の右の端の 0 を踏むと、箱が < を踏んで平らになる。
#       宙の 1 に跳んで触れて l を閉じ、塔の左を下りる。床のトゲを越え、> にもう一度触れて切る。左の壁を上って G へ。
# 素直な手: 平らになったらすぐ > を切る。箱が戻って < を切り、平らに戻る。もう塔に上れず、1 に届かない（R でやり直す）。
#           上の部屋に着いてすぐ 1 に触れると、l が先に閉じる。箱は < のすぐ先で止まり、やはり戻ってくる。
#           2 は < の手前の m を閉じる。閉じても、戻る箱は < を踏んでから m に当たる。
# トゲ: 塔の左の面のくぼみに1マスずつ2つ。左の壁の上り道に2マスのくぼみ。床に2マス。
#       2026-12-12: 左の壁の下のほうのくぼみ（1マス）は外した。くぼみの角に立てば、> を使わずに星を取れた。
# 星: (6, 6)。まん中の柱の下。右に傾いて塔の面を上っている間に、面から左へ跳ぶと届く。
#     その跳びは必ず > を通って切ってしまう。床へ下りてから > に触れ直し、塔を上り直す。ゴールより切り替えが2回多く、寄り道は3.0秒。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w4kit import *

MAP = '''
###################
##G #####  1     2#
##  #####         #
##  #####        0#
##  ####  #########
#X  ####  X########
#X  ####  #########
##    *   #########
##        X########
##   >    #########
##        #########
##        #########
## S  XX  #Bam< l #
###################'''

t = stage('d4-9', MAP, '> 0 < 1 >', dead_ok=True, each=False)   # 要るものとおとりは下で見る


def needed_each(name, text, want):
    """スイッチ・ボタン・箱を1個ずつ外して解く。want は (x, y) → True（要る）か False（おとり）。
    要るものは外すと解けず、おとりは外しても解けること"""
    notes = []
    ok = True
    for (x, y, c, sol) in search.drop_each(text):
        need = want.get((x, y), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s%s' % (c, x, y, 'needed' if need else 'decoy', '' if good else ' NG'))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


needed_each('d4-9', t, {(17, 12): False})
replaced('d4-9', t, {'no lock gate l': [(16, 1, ' ')],
                     'l shut before the box passes': [(16, 1, '#')],
                     'lock gate before < (m place)': [(13, 1, 'l'), (16, 1, ' ')]})
star_needs('d4-9', t, {'no >': [(5, 4, ' ')]})


def lock_first(name, text):
    """届く状態と手を全部並べて見る。
    - ゴールに触れるときは、いつも < だけが入っていて（左へ傾いて）、箱は閉じた l の奥（x=17）にある
    - l が開いたまま > を切る手（素直な手）の後は、どうやってもゴールできない"""
    moves = search.explore(text)
    back, good = {}, set()
    for p, a, q in moves:
        if q.won:
            good.add(search.key(p))
        else:
            back.setdefault(search.key(q), set()).add(search.key(p))
    stack = list(good)
    while stack:
        for k in back.get(stack.pop(), ()):
            if k not in good:
                good.add(k)
                stack.append(k)
    wins = [(p, q) for p, a, q in moves if q.won]
    odd = [q for p, q in wins if tuple(q.sec) != (-1.0, 0.0) or not q.tog.get(1) or q.boxes[0][0] < 16.5]
    early = [(p, q) for p, a, q in moves if not q.won and not p.tog.get(1) and p.on.get((14, 1))
             and any(e[0] == 'switch' and e[2] == '>' and not e[3] for e in q.log)]
    saved = [q for p, q in early if search.key(q) in good]
    ok = bool(wins) and not odd and bool(early) and not saved
    print('    %-58s %d wins, %s; cut > with l open %d times, %s  %s' % (
        name + ': lock before cutting >', len(wins), 'odd win NG' if odd else 'always < alone with the box locked',
        len(early), 'some still solvable NG' if saved else 'never solvable after', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


lock_first('d4-9', t)
finish()
