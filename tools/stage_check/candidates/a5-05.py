# 形 天井裏
# 気づく 閉じる戸を天井にすると、床トゲの真上で折り返せる。
# 選ぶ ゴールの真上へ続く戸を飛ぶ前に実体にする。
# やる 浮いて後方のボタンを押し、トゲの天井より下の戸に着いてゴールの縦穴へ跳び下りる。
# 素直な手 戸を出さずに上へ飛ぶと天井のトゲに着く。
# 星 (1, 12)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a5-05'] = [(1, 12)]
c = Canvas(23, 14)
c.put(0, 0, 'XXXXXXXXXXXXXXXXXXXXXXX')
c.put(1, 0, '                      X')
c.put(2, 0, '                      X')
c.put(3, 0, '                      X')
c.put(4, 0, '         kkkkkkkkkkkkkX')
c.put(5, 0, '                      X')
c.put(6, 0, '                      X')
c.put(7, 0, '          X           X')
c.put(8, 0, '0       XXX           X')
c.put(9, 0, '       ####           X')
c.put(10, 0, '       ####           X')
c.put(11, 0, '       ####           X')
c.put(12, 0, '       ####XX  G   XX X')
c.put(13, 0, '^   S  ########    ###X')
stage('a5-05', c.text(), '^ 0', wide=True)
