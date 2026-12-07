# 形 横穴
# 気づく 天井をよけるために下向きの重力を足す。
# 選ぶ 二つの溝を越す低い弧を選ぶ。
# やる 後ろの下を踏み、床の切れ目より手前から跳ぶ。
# 素直な手 普通の歩き跳びでは頭が天井のトゲに触れる。
# 星 (27, 2)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a2-01'] = [(27, 2)]
c = Canvas(27, 6)
c.put(1, 0, '      XXXXXXXXXXXXXXXX')
c.put(4, 0, 'v  S                    G')
c.put(5, 0, '########XX######XX#########')
stage('a2-01', c.text(), 'v', wide=True)
firm('a2-01')
