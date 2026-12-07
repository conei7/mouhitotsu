# 形 左右の箱室
# 気づく 同じ左重力でも最初から動ける箱と戸の上で待たされる箱がある。
# 選ぶ 最初の箱で戸を開けてから二つ目を床の高さに降ろす順を読む。
# やる 左を入れ、片方の箱で支えを開けてもう一方の箱を低いボタンへ送る。
# 素直な手 自分でボタンへ向かうと箱室の床が頭上をふさぐ。
# 星 (1, 5)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a4-11'] = [(1, 5)]
c = Canvas(22, 10)
c.put(0, 0, '          #')
c.put(1, 0, '          #      B')
c.put(2, 0, '          #aaaaaaaaaa')
c.put(3, 0, '0    B    #1')
c.put(4, 0, '######################')
c.put(5, 0, '   b     XX')
c.put(6, 0, '   b           X')
c.put(7, 0, '   b')
c.put(8, 0, '   b')
c.put(9, 0, ' G b   XX   XX   S   <')
stage('a4-11', c.text(), '< 0 1', wide=False)
