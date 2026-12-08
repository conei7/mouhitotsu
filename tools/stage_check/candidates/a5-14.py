# 形　仕切りの裏
# 気づく　出口を隠す仕切りは、先に反対の壁まで飛ぶと背後へ回り込める。
# 選ぶ　先に低い位置へ下りてから高い出口を狙う。
# やる　浮いて低い窓をくぐり、右壁の低い帯を蹴って仕切り裏のゴールへ斜めに飛ぶ。
# 素直な手　高い方へ直行すると正面の壁とトゲに行く手をふさがれる。
# 星　(24, 15)。床の (19.9, 0.9) 付近からゆっくり跳ぶと取れる。寄り道は5.10秒。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a5-14'] = [(24, 15)]
c = Canvas(24, 15)
c.put(0, 0, '       X          XXXX')
c.put(1, 0, '       X               X')
c.put(2, 0, '       X               X')
c.put(3, 0, '       X               X')
c.put(4, 0, '       X      X        X')
c.put(5, 0, '       X      XG       X')
c.put(6, 0, '       X      X        X')
c.put(7, 0, '       X      X        X')
c.put(8, 0, '       X               X')
c.put(12, 0, '              X')
c.put(13, 0, '       X      X')
c.put(14, 0, '^  S   X XXXXXX')
stage('a5-14', c.text(), '^', wide=True)
