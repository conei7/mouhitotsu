# 形 壁の下り窓
# 気づく 壁を歩くと触れるトゲの帯は、帯より高い所から外へ跳ぶとまとめて越せる。
# 選ぶ 着ける高さの範囲から下向きの跳びを始める地点を選ぶ。
# やる 右壁の上部へ渡り、壁から離れる跳びで二つの危険帯の間へ着く。
# 素直な手 下から壁を登ると張り出したトゲに道をふさがれる。
# 星 (31, 26)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a2-12'] = [(31, 26)]
c = Canvas(31, 31)
c.put(7, 0, '>   S                  XX')
c.put(8, 0, '#####XX######')
c.put(13, 0, '                  X')
c.put(14, 0, '                  X')
c.put(15, 0, '                  X')
c.put(16, 0, '                  X           X')
c.put(17, 0, '                  X')
c.put(18, 0, '                  X')
c.put(19, 0, '                  X')
c.put(20, 0, '                  X')
c.put(21, 0, '                  X')
c.put(22, 0, '                  X')
c.put(23, 0, '                  X           X')
c.put(24, 0, '                  X')
c.put(25, 0, '                  X')
c.put(26, 0, '                  X')
c.put(27, 0, '                  X')
c.put(28, 0, '                  X')
c.put(29, 0, '                  X           G')
c.put(30, 0, 'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX')
stage('a2-12', c.text(), '>', wide=True)
firm('a2-12')
