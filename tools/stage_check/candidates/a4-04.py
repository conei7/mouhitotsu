# 形 段差
# 気づく 下の箱が先に抜けると、上の箱だけが出口を開ける高さに残る。
# 選ぶ 二段積みを崩す向きと、開いた戸を抜ける跳びを選ぶ。
# やる 右へ傾けて上の箱に高いボタンを押させ、低い天井の次で大きく跳ぶ。
# 素直な手 一段下の箱だけをボタンへ送っても高さが合わない。
# 星 (17, 1)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a4-04'] = [(17, 1)]
c = Canvas(21, 10)
c.put(2, 0, '    B    0')
c.put(3, 0, '    B')
c.put(4, 0, '#####################')
c.put(5, 0, '            XX    a')
c.put(6, 0, '                  a')
c.put(7, 0, '                  a')
c.put(8, 0, '                  a')
c.put(9, 0, '>  S   XX   XXX   a G')
stage('a4-04', c.text(), '> 0', wide=False)
