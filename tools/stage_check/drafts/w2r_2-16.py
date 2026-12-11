# ---------------------------------------------------------------- d2-16 下を足すと、右へ落ちる線が急になる（16番め。ファイル 2-16 の作り直し）
# 2026-12-11 に作り直した。前の面のテーマは「下と横を重ねると、低く遠くへ跳べる」。作者に★★/★と言われた。
#   「順番にスイッチを押すだけで、ただのイライラ棒」「星は脇道にちょっとそれただけ」。
#   使うのは > と v。> だけだと45度の斜めに落ち、v を足すと急な斜めに落ちる。跳びも変わる。
# 形: 一画面。左下に S と床すれすれの >。まん中に柱があり、下は高さ2のトンネル。柱の上の右のふちに v。
#     柱の右は広い空。奥の高い台に G。右下の床と右の壁はトゲ。
# 気づく: 柱は > で左の面を登る。上のふちには v があり、踏んでから跳ぶと落ちる線が急になって G の台に届かない。
#         v を足してゆっくり歩いて落ちると、柱のすぐ右を急な線で落ちてトゲの手前の床に下りられる。> だけで落ちると奥のトゲまで流れる。
# 選ぶ: 柱の上で v を踏むか、ふちの手前から跳ぶか。星を取るなら v を踏んで落ち、戻ってもう一度 v を踏んで切る。
# やる: S の先で跳んで > に触れ、柱の左の面を登る。上で v の手前から跳ぶと、> の弧で G の台の左の面に着く。登って G へ。
# 素直な手: 柱の上をふちまで歩いて跳ぶ。ふちの v を踏むので > と v で急に落ち、右下のトゲでやられる。
# トゲ: 右下の床（4マス）と右の壁（8段）。> だけで落ちたとき、v を足して走って跳んだときや普通に歩いて落ちたときに当たる。
# 星: 柱の上のふちのすぐ右下（x=10, y=7）。v を足してゆっくり歩いて落ちる急な線の上にだけある。> だけの線や弧は通らない。
#     下りる床はトゲの2マス手前で、普通の速さで歩いて落ちるとトゲまで流れる。
#     戻るにはトンネルを抜けて柱を登り直し、v をもう一度踏んで切る。ゴールより切り替えが2回多い（v を入れて、切る）。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2kit import *

c, at, rect = grid(22, 14)
rect(6, 8, 3, 8)                     # 柱（上に立つのは y=9）。下は高さ2のトンネル
rect(1, 3, 6, 12)                    # S の上。どの道にも使わない（柱の左は幅2を空ける）
rect(15, 20, 9, 9)                   # G の台（立つのは y=10）
rect(16, 19, 1, 1, 'X'); rect(20, 20, 1, 8, 'X')   # 右下の床と右の壁のトゲ
at(1, 1, 'S')
at(3, 2, '>')                        # 床すれすれ。歩くだけでは触れず、跳ぶと触れる
at(8, 9, 'v')                        # 柱の上の右のふち。踏むのはおとり（星への鍵）
at(20, 10, 'G')
at(10, 7, '*')
stage('d2-16', c.text(), '>', each=False)
needed_each('d2-16', MAPS['d2-16'], {(8, 9): False})
star_needs_switch('d2-16')
no_zero_g('d2-16', MAPS['d2-16'])
firm('d2-16')


def v_must_be_off(name, text):
    """ゴールに触れるときは、いつも > だけ（v は切れている）。
    柱の上で v を踏んだまま右へ走って跳ぶと（素直な手）、どこからでもやられる"""
    won_v, alive = [], []
    for (p, a, q) in search.explore(text):
        if q is not None and q.won and tuple(q.sec) != (1.0, 0.0):
            won_v.append(tuple(q.sec))
        if tuple(p.sec) == (1.0, -1.0) and 5.5 <= p.pos[0] <= 9 and p.pos[1] > 8.5 and a == ('jumpwalk', 1) and q is not None:
            alive.append((round(p.pos[0], 1), round(q.pos[0], 1), round(q.pos[1], 1)))
    ok = not won_v and not alive
    print('    %-58s %s, %s  %s' % (name + ': naive jump with v',
                                     'goal with v NG %s' % won_v[:2] if won_v else 'goal only without v',
                                     'run-jump with v survives NG %s' % alive[:2] if alive else 'run-jump with v dies',
                                     'ok' if ok else 'NG'))
    stagekit.results.append(ok)


v_must_be_off('d2-16', MAPS['d2-16'])
finish()
