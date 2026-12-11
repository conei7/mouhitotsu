# 星の下書き: 3-17 下と右を重ね、下だけ切る（作者の並びでは 3-14）
# 動かし方: PYTHONIOENCODING=utf-8 python tools/stage_check/drafts/w3s_3-17.py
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


# ---------------------------------------------------------------- 3-17 下と右を重ね、下だけ切る
# Neon の n3-05（2026-12-08）。
# 形: 一画面の3階建ての輪（18x16）。中段で下スイッチを入れて下段を潜り、右の壁を登って上段を戻り下スイッチを切って中段の谷を越す。
# 気づく: 下スイッチだけでは右の壁を登れず右スイッチだけでは下の低いトゲ道を潜れないので、両方を重ねて右の壁を登ってから下スイッチだけ切る。
# 選ぶ: 先に下スイッチを入れて低い道を抜けて右スイッチを重ねて0を押し、上段を戻って下スイッチを切ってから中段の長い谷を越える。
# やる: 中段の左で下スイッチを入れて下段へ降り、2つの穴を低く跳んで右スイッチを重ね右の壁を登って0を押す。上段の溝を左へ跳び戻って下スイッチを切り、右傾きだけで中段の7マスの谷を跳んでゴールへ入る。
# 素直な手: 下スイッチを入れずに下段を跳ぶと天井のトゲに当たり、上段から戻ったあと下スイッチを切らずに中段の谷へ跳ぶと距離が足りない。
# 星: (5, 11)。中段の左の部屋の天井の下、扉 a の左の面のてっぺん。閉じた a の面を右傾きで上がって取る。
#   ゴールへの道では 0 を1回押すので、上段から中段へ下りたときには a が開いていて上る面が無い。
#   右の壁を登るときに 0 を2回押して a を閉じたままにし、上段から中段へ下りて a の面を上がる。
#   取ったあとは a を開けに、下段と右の壁をもう一周して 0 を押す。ゴールだけより 0 を2回多く押す（star_cost で +2、寄り道は7.8秒）。
#   2周めの下段は右傾きのまま低いトゲ天井の下を跳ぶ。
# 2026-12-12 に星を置き直した。作者に星が「ノーリスク」と言われた。前の (12, 11) はゴールへ跳ぶ弧の上にあり、寄り道は1.1秒だった。
#   下段の左の壁ぎわ（(1, 3..5)）を埋めた。右傾きで下段から中段へ登り直す道が無くなり、0 を押す前の a の面へは行けない。
#   重力がふつうなら、(2, 4) の段から今までどおり中段へ登れる。
MAP = '''
##################
#                #
#               0#
#  ######X###### #
#    *a        # #
#     a        # #
#     a        # #
#     a        # #
#v   Sa       G# #
##   ##XXXXXXX## #
##   XXXXXXXXX   #
###              #
##               #
##             > #
#####XX##XX#######
##################'''

stage('s3-17', MAP, 'v > 0 v')
star_needs('s3-17', MAPS['s3-17'], '0')
star_extra('s3-17', MAPS['s3-17'], 2)
finish()
