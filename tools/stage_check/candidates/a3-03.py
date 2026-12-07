# 形 向かい合う戸
# 気づく 同じ番号の戸でも最初の状態で行き先が逆になる。
# 選ぶ 戻る道がふさがる前にボタンの向こう側で跳ぶ。
# やる 右で谷を越して奥の壁へ行き、ボタンで下の出口を開けて戻る。
# 素直な手 往路の扉から引き返そうとすると閉じた戸に当たる。
# 星 (4, 9)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a3-03'] = [(4, 9)]
c = Canvas(27, 13)
c.put(0, 0, '                k         0')
c.put(1, 0, '                k')
c.put(2, 0, '                k')
c.put(3, 0, '                k')
c.put(4, 0, '>S              k')
c.put(5, 0, '###########XXXXXXX####aa###')
c.put(6, 0, '       a')
c.put(7, 0, '       a')
c.put(8, 0, '       a')
c.put(9, 0, '       a       XXX')
c.put(10, 0, '       a')
c.put(11, 0, '  X G  a')
c.put(12, 0, '#############XX####XX######')
stage('a3-03', c.text(), '> 0', wide=True)
