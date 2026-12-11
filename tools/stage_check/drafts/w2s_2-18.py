import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2kit import *
import star_cost

# ---------------------------------------------------------------- 2-18 下を2つ重ねて潜り、上で1つずつ戻す
# Neon の n2-06（2026-12-08）。
# 2026-12-09 の夕方に作り直した。作者に「星に意味が無い」「何にも使わない空間を作らないで」と言われた。
#   前の星は下段で上を2つ戻してから、ふつうに跳ぶだけで取れた。星を下段の左の低いトゲ天井の小部屋へ移し、^ をもう一度踏んで重さを戻さないと取れなくした。
#   中段の左の端・下段の左の隅・上段の右上の使わない所を埋め、中段の穴を右へ寄せた。1段低くして一画面（20x16）にした。
# 2026-12-11 に星を直した。作者に「星をとる場合は二個目のスイッチを押して難易度上げてください的な感じかと思いきや、
#   絶対に取らなきゃいけなくて星の意味がほぼない」と言われた。2個目の v を、ゴールには要らず星にだけ要るスイッチにした。
#   ゴールは v を1つ入れた重さ2倍で行ける。中段を高さ3にして床に3マスの穴を開け、重さ3倍では越えられなくした。
#   上段の穴を1つにして、中段の右に星の小部屋を空けた。下段は高さ4にし、^ は1つにした（v 1つの人が ^ を2つ踏んで無重力になる所を無くした）。
# 形: 3階建てのS字の下り（20x16）。上段は右へ、中段は左へ、下段は右へ進む。中段の右に、高さ2のトゲ天井の小部屋がある。
# 気づく: 下を足すと跳びが低くなり、トゲ天井の下でも跳べる。そのぶん跳びは短くなり、下を2つ重ねると中段の3マスの穴を越えられない。
# 選ぶ: 中段の宙の v を取るか。取ると小部屋の星へ行けるが、もう一度触れて切らないと先へ進めない。
# やる: 上段の後ろの v で重さを2倍にし、トゲ天井の下で3マスの穴を越えて中段へ落ちる。中段の3マスの穴を越え、左の穴から下段へ降りる。
#       下段の穴を越え、宙の ^ に跳んで触れて重さを戻し、2マスの段に登ってゴールへ入る。
# 素直な手: 前のように中段の v も取ると、重さ3倍で中段の穴を越えられない。^ に触れずに段へ跳んでも届かない。
# トゲ: 上段の天井と3マスの穴。中段の3マスの穴（下段の穴の上の天井を兼ねる）。中段の右の小部屋の天井と、床の2マス。
# 星: (18, 7)。中段の右の小部屋の奥。小部屋は高さ2のトゲ天井で、手前の床に2マスのトゲがある。
#     重さ2倍のまま跳ぶと天井に当たる。宙の v (12, 8) に跳んで触れて重さ3倍にすると、低く跳んでトゲを越えられる。
#     帰りも低く跳んで戻り、もう一度 v に跳んで触れて切る。切らないと中段の穴を越えられない。切り替えはゴールより2回多い（寄り道は約3秒）。
# 中段の v は星のためのもの。ゴールには要らないので、1個ずつ外す調べでは「じゃま」と見る。
MAP = '''
####################
#    XXXXXX#########
#          #########
#          #########
# v S      #########
######XXX  #########
#              XXXX#
#           v      #
#                 *#
#  ##XXX#######XX###
#                  #
#                 G#
#          ^   #####
#              #####
#####XXX############
####################'''.strip('\n')

HEAVY = -150.0     # 重さ3倍の重力の y はおよそ -152.8。2倍は -101.9


def heavy_stays_up(name, text):
    """重さ3倍のまま中段の床（y=6）より下へ行く状態が無いこと。重ねたままでは中段の3マスの穴を越えられない"""
    bad = [q for (p, a, q) in search.explore(text) if q is not None and q.gravity()[1] < HEAVY and q.pos[1] < 6]
    ok = not bad
    print('    %-58s %s  %s' % (name + ': heavy stays in the middle', 'never below' if ok else 'heavy at (%.1f,%.1f)' % bad[0].pos, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_gravity(name, text, want):
    """星に触れたときの重力の y が、いつも want(y) を満たすこと（やられた手は数えない）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    base_step = P.step
    now, got = [], []

    def step(s):
        base_step(s)
        if any(stagekit.star_hit(s.pos, c, stagekit.STAR_R + 0.05) for c in stars_):
            now.append(s.gravity()[1])
    P.step = step
    try:
        start = search.settle(P(World(text)))
        seen = {search.key(start)}
        queue, head = [start], 0
        while head < len(queue):
            p = queue[head]; head += 1
            for act in search.actions(p):
                del now[:]
                q = search.apply(p, act)
                if q is None:
                    continue
                got.extend(now)
                if q.won:
                    continue
                k = search.key(q)
                if k not in seen:
                    seen.add(k)
                    queue.append(q)
    finally:
        P.step = base_step
    ok = bool(got) and all(want(g) for g in got)
    print('    %-58s %s  %s' % (name + ': star gravity', 'gravity y %s' % sorted(set(round(g, 1) for g in got)), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_extra(name, text, at_least):
    """星に触れてゴールするには、ゴールだけより at_least 回以上多くスイッチを切り替えること（star_cost.py と同じ数え方）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    best, via, n = star_cost.table(text.replace('*', ' '))
    notes, ok = [], bool(stars_)
    for xy in stars_:
        v = via.get(xy)
        good = v is not None and v[0] - best[0] >= at_least
        ok &= good
        notes.append('%s +%d switches, +%.1fs' % (xy, v[0] - best[0], v[1] - best[1]) if v else '%s cannot take' % (xy,))
    print('    %-58s %s  %s' % (name + ': star extra switches', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


stage('s2-18', MAP, 'v ^', each=False)
needed_each('s2-18', MAPS['s2-18'], {(12, 8): False})
star_needs_switch('s2-18')
no_zero_g('s2-18', MAPS['s2-18'])
firm('s2-18')
heavy_stays_up('s2-18', MAPS['s2-18'])
star_gravity('s2-18', MAPS['s2-18'], lambda g: g < HEAVY)
star_extra('s2-18', MAPS['s2-18'], 2)
finish()
