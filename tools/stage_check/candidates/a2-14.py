# 形 狭い出入口
# 気づく 右に足した重力は床で走って跳ぶと一度左へふくらむ。
# 選ぶ 頭上のトゲの右端から離れて踏み切り、出発直後のふくらみをかわす。
# やる 右を入れて二つのトゲの幕の間から跳び、上空のゴールを右壁から拾う。
# 素直な手 幕の真下から跳ぶと左へふくらんだ頭がトゲに当たる。
# 星 (30, 3)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a2-14'] = [(30, 3)]
c = Canvas(30, 10)
c.put(2, 0, '                             G')
c.put(6, 0, '      XX         XX')
c.put(8, 0, '>   S')
c.put(9, 0, '#########XXXXX######XXXXXX####')
stage('a2-14', c.text(), '>', wide=True)
firm('a2-14')
