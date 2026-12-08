# 形　谷の往復
# 気づく　行きは箱の横へ降り、帰りは同じ谷で箱の上に乗って高い出口へ折り返す。
# 選ぶ　帰りは谷を渡り切る前に箱へ乗り直し、棚の高さを取る。
# やる　右の宙の鍵でふたを開け、同じ谷を戻って箱から左上の出口へ跳ぶ。
# 素直な手　対岸の鍵だけを取って床を戻っても、左の棚は一段高くて上がれない。
# 星　(9, 7)。床の (3.3, 4.9) 付近から走って跳ぶと取れる。寄り道は2.52秒。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a4-13'] = [(9, 7)]
c = Canvas(20, 12)
c.put(3, 0, 'XX')
c.put(5, 0, '  G           XX')
c.put(6, 0, 'aaaaaa          XX')
c.put(8, 0, '#####             0')
c.put(10, 0, '        B')
c.put(11, 0, '   S X     XXX')
stage('a4-13', c.text(), '0', wide=False)
each_needed('a4-13', MAPS['a4-13'], {'platform 1': [(8, 0, 4)]})
