# 星の下書き: 3-11 飛び石（作者の並びでは 3-4）
# 動かし方: PYTHONIOENCODING=utf-8 python tools/stage_check/drafts/w3s_3-11.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3kit import *
import star_cost


def star_extra(name, text, at_least, want=True):
    """星に触れてゴールするには、ゴールだけより at_least 回以上多くスイッチやボタンを切り替えること（star_cost.py と同じ数え方）。
    want=False は、at_least 回より少なく取れることを見る（足したものが要ることの確かめ）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    best, via, n = star_cost.table(text.replace('*', ' '))
    notes, ok = [], bool(stars_)
    for xy in stars_:
        v = via.get(xy)
        good = v is not None and (v[0] - best[0] >= at_least) == want
        ok &= good
        notes.append('%s +%d switches, +%.1fs' % (xy, v[0] - best[0], v[1] - best[1]) if v else '%s cannot take' % (xy,))
    print('    %-58s %s  %s' % (name + ': star extra switches', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_cannot(name, text):
    """星に触れてゴールする道が無いこと（足した足場が要ることの確かめ）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    best, via, n = star_cost.table(text.replace('*', ' '))
    ok = bool(stars_) and all(xy not in via for xy in stars_)
    print('    %-58s %s  %s' % (name + ': star', 'cannot take' if ok else 'can take', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def cleared(text, cells):
    """cells の (x, y) を空けたマップ"""
    rows_ = [list(r) for r in text.split(chr(10))]
    for x, y in cells:
        rows_[len(rows_) - 1 - y][x] = ' '
    return chr(10).join(''.join(r) for r in rows_)


# ---------------------------------------------------------------- 3-11 飛び石
# 2026-12-07 に足した。Astra が作った候補 a3-02（docs/design/面の候補.md）。
# 形 飛び石
# 気づく ボタンで谷に出る足場は、同時に頭の上のひさしにもなる。
# 選ぶ 足場のどこで踏み切るか。ひさしの下では跳べず、ひさしを出てすぐはその上のトゲに当たる。
# やる 右を入れて側壁のボタンを押し、谷に足場とひさしを出す。足場の右の端まで歩いてから跳ぶ。
# 素直な手 足場に乗ってすぐ跳ぶと、ひさしに頭を打って足場に戻される。歩いて落ちると谷のトゲに降りる。
#   2026-12-09 に対岸の床を3マス左へのばした。ひさしが無ければ乗ってすぐの跳びで届くので、ひさしが踏み切る所を決める。
# 星: (2, 7)。左の壁ぎわの高い宙で、ボタンのすぐ右上。
#   ボタンの右下の (3, 6) に、扉 a のブロックを1つ足した。押す前は床から届かず、押すと消える。
#   ボタンを押して右へ傾けたあと、壁ぎわからもう一度跳んでボタンを押し直す。ブロックが戻り、その上に乗れる。
#   ブロックから跳んで星を取る。降りながらボタンを3回目に押し、足場とひさしを出し直す。
#   ゴールだけよりボタンを2回多く押す（star_cost で +2、寄り道は2.4秒）。トゲは無い。
#   ブロックが無ければ星に届かない。
# 2026-12-12 に星を置き直した。作者に星が「ノーリスク」と言われた。前の (19, 7) は、ゴールへ行く間にあるひさしを上るだけで取れた。
#   ブロック a を足し、星を左上の宙へ移した。ボタンで出る段 k を左の床の上に足す案は、ゴールへの道で頭を打たせるのでやめた。
from stagekit import Canvas, each_needed
c = Canvas(41, 8)
c.put(1, 0, '                    XXX')    # ひさしの右の上のトゲ。ひさしを出てすぐ跳ぶと当たる
c.put(2, 0, '                  kkk')      # ひさし。足場に乗ってすぐ跳ぶと頭を打つ。左の面を上がると上に乗れる
c.put(3, 0, '0')
c.put(1, 1, '*')
c.put(6, 0, '>   S             kkkkkk               G')
c.put(2, 2, 'a')                    # ボタンの右下のブロック。押すと消える。星のためだけの足場
c.put(7, 0, '##########XXXXXXXXXXXXXXXXXXX############')
stage('s3-11', c.text(), '0 >', wide=True)
star_needs('s3-11', MAPS['s3-11'], '0')
each_needed('s3-11', MAPS['s3-11'], {'platform 1': [(6, 18, 23)]})


def overhang(name, text, cells):
    """足場に乗った所ですぐ跳ぶと、ひさしがあれば足場に戻り、ひさしが無ければ対岸の床に着く"""
    plan = PLANS[name]
    p = search.settle(P(World(text)))
    i = 0
    while not (p.n == (0, 1) and 18 < p.pos[0] < 25 and p.pos[1] < 4):
        p = search.apply(p, plan[i]); i += 1
    act = next(a for a in plan[i:] if a[0] not in ('walk', 'swalk'))
    bare = [list(r) for r in text.split(chr(10))]
    for x, v in cells:
        bare[len(bare) - 1 - v][x] = ' '
    bare = chr(10).join(''.join(r) for r in bare)
    pb = search.settle(P(World(bare)))
    for a in plan[:i]:
        pb = search.apply(pb, a)
    q0, q1 = search.apply(p, act), search.apply(pb, act)
    ok = q0 is not None and q0.pos[0] < 25 and q1 is not None and q1.pos[0] > 29.5
    print('    %-58s %s' % (name + ': jump at once hits the overhang', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


overhang('s3-11', MAPS['s3-11'], [(x, 6) for x in range(19, 22)])

star_extra('s3-11', MAPS['s3-11'], 2)
star_cannot('s3-11 without the block', cleared(MAPS['s3-11'], [(3, 6)]))   # ブロックが無ければ星に届かない
finish()
