# 形　斜めの折り返し
# 気づく　天井の鍵に着く位置で、次の斜め跳びが門のどちら側へ向かうかが決まる。
# 選ぶ　先の扉を見て天井の左右どちらに着くかを選ぶ。
# やる　浮いて最初の幕を対角に渡り、天井のボタンから上のトゲに沿って跳び下りる。
# 素直な手　天井を端まで歩くとトゲがあり、一直線にはゴールへ進めない。
# 星　(22, 2)。右の壁の (25.1, 2.9) 付近からゆっくり跳ぶと取れる。寄り道は3.36秒。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a5-15'] = [(22, 2)]
c = Canvas(25, 13)
c.put(0, 0, '         0   X XXXXX')
c.put(1, 0, '             X X')
c.put(2, 0, '             X X')
c.put(3, 0, '             X X')
c.put(4, 0, '             X X')
c.put(5, 0, '               a')
c.put(6, 0, '        X      a')
c.put(7, 0, '        X      a')
c.put(8, 0, '        X      a')
c.put(9, 0, '        X      a        G')
c.put(10, 0, '        X      a')
c.put(11, 0, '        X      a')
c.put(12, 0, '^   S   X      a    XXX')
stage('a5-15', c.text(), '^ 0', wide=True)
