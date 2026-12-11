# ---------------------------------------------------------------- d2-04 上の > は、< を打ち消すために使う（5番め。ファイル 2-4 の作り直し）
# 2026-12-11 に作り直した。前の面は「宙のスイッチに跳びこむと、右の壁まで流される」で、作者に★★/★と言われた。
#   「テーマが最初の一瞬で終わる。大部分は傾いたまま進むだけ」「星が予告線どおりでなく、取れなそうに見えて取れる」。
#   この面で初めて「どのスイッチを先に踏むか・踏まないでおくか」を考えさせる。使うのは < と > だけ。
# 形: 一画面。まん中に高い柱があり、下は高さ2のトンネル。柱の上から細い縦穴が下りていて、底に G がある。
#     縦穴の両側の壁はトゲ。柱の上の宙に > がある。左の低い台に S、その後ろ（左の端）に >。右の床に <。
# 気づく: 縦穴は傾いたまま落ちると流れて壁のトゲに当たる。まっすぐ落ちるには、柱の上で平らでなければならない。
#         柱には傾けないと登れない。上で平らに戻すスイッチは > しかない。だから下で入れておくのは逆の <。
# 選ぶ: S の後ろの > と、トンネルの向こうの < のどちらを入れて柱に登るか。
# やる: トンネルを抜けて < を踏み、跳んで柱の右の面に着いて登る。上で跳んで宙の > に触れ、平らに戻って縦穴へ落ちる。
# 素直な手: これまでの面のように S の後ろの > を踏み、そばの柱の左の面を登る。上の > に触れると右が2つになり、
#           触れなくても右が1つのままで、どちらも縦穴で流れてトゲに当たる。S の台には傾いたまま戻れないので、
#           > を切りに戻れない。< を足して打ち消し、もう一度柱を登って上の > を切るまで終われない。
# トゲ: 縦穴の両側（4段）。柱の左の面のいちばん下に1つ。
# 星: 柱の左の面（x=5, y=5）。外れの > を入れないと取れない（左の面に立つには右が要る）。
#     床から跳んで面に着くと、低く着いた所の下に面のトゲがある。取ったら面を歩いて下りるとトゲに当たる。
#     星を取ると > が入ったままなので、ゴールまでに < を足し、もう一度柱を登って上の > を入れて切るか、
#     < で平らに戻って S の台へ跳び上がり、> を切ってから右の面を登り直す。ゴールより切り替えが2回多い。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2kit import *

c, at, rect = grid(18, 14)
rect(1, 2, 1, 2)                     # S の台。傾いていると戻れない（右の面は < でないと立てず、跳んでも届かない）
rect(6, 11, 3, 9)                    # 柱。下は高さ2のトンネル
rect(8, 9, 4, 9, ' ')                # 縦穴（幅2）
rect(7, 7, 4, 8, 'X'); rect(10, 10, 4, 8, 'X')   # 縦穴の両側のトゲ
rect(5, 5, 3, 3, 'X')                # 柱の左の面の下のトゲ
rect(1, 3, 8, 12)                    # 左上。どの道にも使わない
rect(14, 16, 9, 12)                  # 右上。どの道にも使わない
at(8, 4, 'G')
at(1, 3, '>'); at(2, 3, 'S')         # S の後ろの > は外れ（星への鍵）
at(10, 11, '>')                      # 柱の上の宙。歩いても触れず、跳ぶと触れる
at(14, 1, '<')
at(5, 5, '*')
stage('d2-04', c.text(), '< >', each=False)
needed_each('d2-04', MAPS['d2-04'], {(1, 3): False})
star_needs_switch('d2-04')
no_zero_g('d2-04', MAPS['d2-04'])
firm('d2-04')


def goal_states(name, text, decoy, key):
    """ゴールに触れたときは、どれも平ら（重力が真下）であること。
    S の後ろの > が入ったままゴールするときは、必ず < も入っていること（素直に > を入れた手は、< で打ち消さないと終われない）"""
    tilted, bare = [], []
    for (p, a, q) in search.explore(text):
        if q is not None and q.won:
            if q.sec[0] != 0:
                tilted.append(p.pos)
            if q.on.get(decoy) and not q.on.get(key):
                bare.append(p.pos)
    ok = not tilted and not bare
    print('    %-58s %s, %s  %s' % (name + ': goal only when level',
                                     'tilted goal NG' if tilted else 'level only',
                                     'goal with the back > and without < NG' if bare else 'the back > always needs <', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def ledge_needed(name, text):
    """S の台を外して S と > を床に置くと、< を使わずに解けること。
    台は、傾いたまま > を切りに戻れなくするためにある（無いと > を2回踏むだけで済む）"""
    g = [list(r) for r in text.split(chr(10))]
    H = len(g)
    for (x, y, ch) in ((1, 1, '>'), (2, 1, 'S'), (1, 2, ' '), (2, 2, ' '), (1, 3, ' '), (2, 3, ' '), (14, 1, ' ')):
        g[H - 1 - y][x] = ch
    ok = search.search(chr(10).join(''.join(r) for r in g))[0] is not None
    print('    %-58s %s  %s' % (name + ': ledge needed', 'no ledge: solvable without <' if ok else 'no ledge: still needs < NG', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


goal_states('d2-04', MAPS['d2-04'], (1, 3), (14, 1))
ledge_needed('d2-04', MAPS['d2-04'])
finish()
