# 形　階段の折り返し
# 気づく　箱から上った棚では、出口と逆側の鍵を取りに行く。
# 選ぶ　左へ登る前に右の棚のどこから鍵へ跳ぶかを選ぶ。
# やる　箱から四段の棚へ上がり、右奥で跳んで戸を開けてから左上の出口へ折り返す。
# 素直な手　最初に上段を目指しても戸の外で止まり、床からは右の鍵に届かない。
# 星　(13, 9)。床の (6.9, 7.9) 付近から走って跳ぶと取れる。寄り道は3.58秒。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a4-12'] = [(13, 9)]
c = Canvas(18, 14)
c.put(0, 0, '     a')
c.put(1, 0, 'X    a')
c.put(2, 0, '     a')
c.put(3, 0, '  G  a')
c.put(4, 0, '     a       XX')
c.put(5, 0, ' X   a')
c.put(6, 0, '     a    X')
c.put(7, 0, '######        0')
c.put(9, 0, '            X')
c.put(10, 0, '        ##########')
c.put(13, 0, ' S    B    XX')
stage('a4-12', c.text(), '0', wide=False)
each_needed('a4-12', MAPS['a4-12'], {'platform 1': [(10, 8, 17)], 'platform 2': [(7, 0, 5)]})
