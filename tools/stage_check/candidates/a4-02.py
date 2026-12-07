# 形 箱の上の道
# 気づく 箱を走らせるとスイッチを二度横切る道が開く。
# 選ぶ 出口へ行く前に箱を返す時機を選ぶ。
# やる 右を入れて箱に奥の左を踏ませ、右を切って箱を左のボタンまで引き戻す。
# 素直な手 箱を右へ送り切っただけでは左端のボタンは押せない。
# 星 (22, 1)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a4-02'] = [(22, 1)]
c = Canvas(22, 9)
c.put(2, 0, '0       B          <')
c.put(3, 0, '######################')
c.put(4, 0, '           XX     a')
c.put(5, 0, '                  a')
c.put(6, 0, '                  a')
c.put(7, 0, '                  a')
c.put(8, 0, '>  S   XX     XX  a G')
stage('a4-02', c.text(), '> < > < 0', wide=False)
