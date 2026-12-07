# 形 二本の縦溝
# 気づく 仕切りを回る場所を下に選ぶと、次の縦溝の天井に立てる。
# 選ぶ 長い仕切りは下でかわし、次の短い仕切りは上でかわす。
# やる 浮いて最初の低い口から飛び、中央の床か天井を蹴って高い口から右へ出る。
# 素直な手 低い口を抜けた高さのまま右へ飛ぶと次の仕切りに当たる。
# 星 (4, 15)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a5-10'] = [(4, 15)]
c = Canvas(29, 15)
c.put(0, 0, '       X  XX        XXX X')
c.put(1, 0, '       X                X')
c.put(2, 0, '       X                X')
c.put(3, 0, '       X                X')
c.put(4, 0, '       X                X')
c.put(5, 0, '       X        X       X')
c.put(6, 0, '       X        X       X')
c.put(7, 0, '       X        X       X')
c.put(8, 0, '       X        X       X')
c.put(9, 0, '       X        X       X')
c.put(10, 0, '       X        X       X')
c.put(11, 0, '                X')
c.put(12, 0, '                X           G')
c.put(13, 0, '                X')
c.put(14, 0, '^  S   XXX      X        XXX')
stage('a5-10', c.text(), '^', wide=True)
