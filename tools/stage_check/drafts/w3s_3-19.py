# 星の下書き: 3-19 重くなる前に、段の上の0を押す（作者の並びでは 3-12）
# 動かし方: PYTHONIOENCODING=utf-8 python tools/stage_check/drafts/w3s_3-19.py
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


# ---------------------------------------------------------------- 3-19 重くなる前に、段の上の0を押す
# Neon の n3-08（2026-12-08）。
# 形: 一画面の2階建ての輪（19x13）。下段は低いトゲ天井の通路で、上段は2マスの段を登って回る高台。
# 気づく: 下スイッチを入れると低いトゲ天井を潜れるが2マス段を登れなくなるので、先に上段の0を押してから下スイッチを入れ切りする。
# 選ぶ: 重力がふつうのうちに上段の0で下の扉 a を開け、下スイッチで低い通路の1を押したあと下スイッチを切って上段の橋 l からゴールへ進む。
# やる: 右の2マス段を登って右の棚の0を押し、降りて下スイッチを入れて低いトゲ天井の3連トゲを越えて1を押す。戻って下スイッチを切って通常重力へ戻し、上段へ登って閉じた橋 l を渡り扉の奥のゴールへ入る。
# 素直な手: 先に下スイッチを入れると2マス段を登れず0へ届かず、1を押したあと下スイッチを切らずにいると上段へ戻れない。
# 星: (15, 10)。上段の右奥のトゲの左横の宙。橋から右上へ跳ぶ弧で取り、0 の棚に降りる。
#   天井の kk は 0 で閉じる。ゴールへ行く間は閉じていて、橋からの弧が kk に当たって星に届かない。
#   橋を出したあとで棚の 0 を押し直して kk を開け、橋へ戻ってから右上へ跳ぶ。弧はトゲ (16, 10) のすぐ横を通る。
#   降りる所は 0 の棚で、もう一度押す。ゴールだけより 0 を2回多く押す（star_cost で +2、寄り道は4.7秒）。
#   橋が無いと上段へ上がれず、この高さへ跳べる足場が無い。
# 2026-12-12 に星を置き直した。作者に星が「ノーリスク」と言われた。前は橋から跳ぶだけで取れ、押す回数は1回多いだけだった。
#   星の場所はそのままにして、天井に 0 で閉じる kk を足した。右上の届かない所（(15..17, 11) と (17, 10)）を埋めた。
MAP = '''
###################
#          kk  ####
###            *X##
# b               #
#Gb               #
#####   ll        #
#                0#
#XXXXXXXXXXX###  ##
#       a         #
#       a     ### #
#     1 a    S   v#
###XX####XXX#######
###################'''

# Editor の自動操作では、段から v へは跳ばずに歩いて降りた。跳ぶと右上の ## の角で頭を打つことがある（2026-12-08）
stage('s3-19', MAP, '0 v 1 v')
star_needs('s3-19', MAPS['s3-19'], '01')
star_extra('s3-19', MAPS['s3-19'], 2)
star_extra('s3-19 without kk', MAPS['s3-19'].replace('k', ' '), 2, want=False)   # kk が無ければ +1 で取れる
finish()
