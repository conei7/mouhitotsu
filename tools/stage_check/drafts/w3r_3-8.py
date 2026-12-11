# ---------------------------------------------------------------- d3-8 落とし戸で下の部屋へ落ちて、閉め直した柱を上る（3番め。ファイル 3-8 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「ボタンを踏むと、立っている壁が消える」。
#   批評は「1本道。3-2 の『押すと立っている面が消える』を2回くり返すだけ」。消える床と壁を、よける物でなく使う物にした。
#   前のファイル 3-8 は縦に高い広い面だった。一画面にした。
# 形: 一画面の2階建て。上の階に S の台・わなの戸・戸と戸の間の台・落とし戸が並ぶ。わなの戸の下はトゲの穴。
#     落とし戸の下は下の部屋。下の部屋の右に柱があり、柱の向こうの小部屋に > がある。柱と落とし戸は同じ 0 で消える。
#     上の階の右は壁で分けてある。G は右の上の隅で、閉じた柱の左の面を上って右の床へ出るしかない。
# 気づく: 落とし戸の 0 を踏むと、床と一緒に柱も消えて下へ落ちる。柱が消えると小部屋の > に届く。
#         > で傾くと壁を上れるが、上る柱はもう無い。下の部屋の左の宙にも 0 があり、柱を戻せる。
# 選ぶ: 下の 0 をいつ押すか。> を取る前に押すと、柱が戻って小部屋へ行けない。
#       下の 0 は落とし戸の 0 の真下にある。0 まで歩いて落ちると、落ちながら下の 0 にも触れてしまう。
# やる: わなの戸の 1 を跳び越え、落とし戸の右の端へ跳んで 0 を踏み、下の 0 をよけて落ちる。柱の跡を通って > を取る。
#       下の部屋へ戻り、跳んで下の 0 に触れて閉じた柱の面に着く。柱を上って右の床へ出て、右の壁を上って G へ。
# 素直な手: S から右へ歩くと、初めに踏むのはわなの戸の 1。戸が消えてトゲの穴へ落ちる。
#           1 を跳び越えて 0 まで歩くと、真下へ落ちて下の 0 を通る。柱が戻り、傾かないまま閉じこめられる。もう一度押せば出られる。
# トゲ: わなの戸の下の穴の底（5マス）。
# 星: (11, 5)。下の部屋の左の上で、落とし戸の 0 と下の 0 を結ぶ線の上。素直に歩いて落ちたときに通る所。
#     星を取ると下の 0 にも触れて柱が戻る。もう一度押して柱を開け、> を取ってから三たび押す。ゴールよりボタンを2回多く押す。
#     わなの 1 はゴールにも星にも要らないおとり。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3kit import *
import star_cost

H = 12
y = rows(H)
c = Canvas(18, H)
c.box(y(12), y(10), 0, 14)         # 上の階の天井。左の上は跳べる高さだけ残す
c.box(y(6), y(1), 0, 2)            # S の台
c.span(y(6), 3, 7, 'b')            # わなの戸（1 で消える）。下はトゲの穴
c.box(y(6), y(1), 8, 9)            # 戸と戸の間の台
c.span(y(6), 10, 12, 'a')          # 落とし戸（0 で消える）
c.box(y(9), y(6), 13, 13)          # 上の階を右の床から分ける壁
c.box(y(9), y(8), 14, 14)          # 柱の上の出口の屋根。上から出口へ入らせない
c.box(y(5), y(1), 15, 15, 'a')     # 柱（0 で消える）。左の面を上ると右の床へ出る
c.span(y(6), 15, 17)               # 右の床（小部屋の天井）
c.put(y(7), 1, 'S')
c.put(y(7), 5, '1')                # わなの 1。歩いて踏むとトゲの穴へ落ちる
c.put(y(7), 11, '0')               # 落とし戸の 0
c.put(y(3), 10, '0')               # 下の 0。落とし戸の 0 の真下の宙
c.put(y(1), 17, '>')               # 小部屋の >
c.put(y(12), 17, 'G')
c.put(y(5), 10, '*')
MAP = pits(c.text(), range(3, 8))  # わなの戸の下の穴の底


def drop_each_want(name, text, want):
    """スイッチとボタンを1個ずつ外して解く。want は (x, y) → True（要る）か False（おとり。外しても解ける）"""
    notes, ok = [], True
    for (x, yy, ch, sol) in search.drop_each(text):
        need = want.get((x, yy), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s' % (ch, x, yy, ('needed' if need else 'decoy') if good else 'NG'))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_extra(name, text, at_least):
    """星に触れてゴールするには、ゴールより at_least 回以上多くボタンやスイッチを切り替えること（star_cost.py と同じ数え方）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    best, via, n = star_cost.table(text.replace('*', ' '))
    notes, ok = [], bool(stars_)
    for xy in stars_:
        v = via.get(xy)
        good = v is not None and v[0] - best[0] >= at_least
        ok &= good
        notes.append('%s +%d presses, +%.1fs' % (xy, v[0] - best[0], v[1] - best[1]) if v else '%s cannot take' % (xy,))
    print('    %-58s %s  %s' % (name + ': star extra presses', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def walk_onto_zero(name, text):
    """1 を跳び越えて右へ歩き続けると、落とし戸の 0 から真下へ落ちて下の 0 にも触れ、柱が戻って下の部屋に閉じこめられる"""
    p = P(World(text))
    jumped, presses = False, []
    while p.t < 6 and not p.dead:
        p.h = 1
        if not jumped and p.gr and p.pos[0] >= 3.5:
            p.jq = 0
            jumped = True
        p.step()
        presses += [(e[2], e[3]) for e in p.log if e[0] == 'button']
        p.log = []
        if jumped and p.gr and p.pos[1] < 2:
            break
    ok = not p.dead and presses == [(0, True), (0, False)] and p.sec == [0.0, 0.0] and 10.5 < p.pos[0] < 15
    print('    %-58s %s at (%.1f,%.1f)  %s' % (name + ': walk onto the 0 and drop', presses, p.pos[0], p.pos[1], 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


t = stage('d3-8', MAP, '0 > 0', each=False)
drop_each_want('d3-8', t, {(6, 7): False})
# 柱が開いていないと小部屋の > に届かず、閉じていないと上れない
replaced('d3-8', t, {'pillar always open': [(16, yy, ' ') for yy in range(1, 6)],
                     'pillar never opens': [(16, yy, '#') for yy in range(1, 6)]})
# S から右へ歩くだけだと、わなの 1 を踏んでトゲの穴へ落ちる
stagekit.play('d3-8: walk right from S (should die)', t, lambda p: (1, False), 'DEAD')
walk_onto_zero('d3-8', t)
star_needs('d3-8', t, '0')
star_extra('d3-8', t, 2)
finish()
