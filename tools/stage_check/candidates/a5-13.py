# 形 通り抜ける照準
# 気づく 水平な往路と斜めの復路の交点にあるボタンを、どちらから通るか選べる。
# 選ぶ 鍵を押す線と出口を抜ける線を壁で結び直す。
# やる 浮いて宙の鍵を押し、トゲに挟まれた開口を抜けて向こう側の床へ下りる。
# 素直な手 鍵を取った高さのまま水平に進むと戸の上のトゲに当たる。
# 星 (1, 12)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a5-13'] = [(1, 12)]
c = Canvas(22, 12)
c.put(0, 0, '        XXXX')
c.put(1, 0, '           X')
c.put(2, 0, '           X')
c.put(3, 0, '       0   X         X')
c.put(4, 0, '           X         X')
c.put(5, 0, '           a         X')
c.put(6, 0, '           a         X')
c.put(7, 0, '           a         X')
c.put(8, 0, '           a')
c.put(9, 0, '           X')
c.put(10, 0, '           X       G')
c.put(11, 0, '^  S       X  XXXX')
stage('a5-13', c.text(), '^ 0', wide=True)
