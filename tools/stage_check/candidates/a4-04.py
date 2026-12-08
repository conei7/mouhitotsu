# 形　段差で分かれる二段の線路
# 気づく　下の箱を段差で止めると、上の箱だけが高い線路を渡れる。
# 選ぶ　二つの線路の高さを見て、どちらの箱が段差を越えるかを読む。
# やる　右を足して箱を段差で分け、上の箱が開けた戸へ下の谷を越えて向かう。
# 素直な手　自分で下の道を跳び切っても、上の線路へ箱を送らないと出口が閉じている。
# 星　(3, 14)。右の壁の (3.1, 10.9) 付近から走って跳ぶと取れる。寄り道は2.56秒。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a4-04'] = [(3, 14)]
c = Canvas(18, 14)
c.put(0, 0, '   #           a')
c.put(1, 0, ' X #           a')
c.put(2, 0, '   #           a')
c.put(3, 0, '   #           a')
c.put(4, 0, '   #           a')
c.put(5, 0, ' X #      XXX  a')
c.put(6, 0, '   #  B   X0X  a')
c.put(7, 0, '   #  B########a')
c.put(8, 0, '   ####   XXX  a')
c.put(9, 0, '   #           a')
c.put(10, 0, '   #           a')
c.put(11, 0, '               a')
c.put(12, 0, '  S            a')
c.put(13, 0, '>    XX   XXX  a G')
stage('a4-04', c.text(), '> 0 >', wide=False)
each_needed('a4-04', MAPS['a4-04'], {'platform 1': [(8, 4, 6)], 'platform 2': [(7, 7, 14)]})
