# 形　二つの天井戸
# 気づく　二枚目の天井を開ける鍵は、一つ目の谷を跳ぶ高さに浮いている。
# 選ぶ　島へそのまま降りるか、宙の鍵へもう一度跳ぶかを選ぶ。
# やる　最初の天井を外して谷を越え、島の左手へ跳び返して次の天井を開く。
# 素直な手　一枚だけ開けて出ると次の跳びが頭で止まる。
# 星　(8, 8)。右の壁の (8.1, 4.6) 付近から走って跳ぶと取れる。寄り道は4.18秒。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a3-09'] = [(8, 8)]
c = Canvas(40, 8)
c.put(0, 0, '        aaaaaaaaa    XX  bbbbbbbb')
c.put(1, 0, 'XX      aaaaaaaaa        bbbbbbbb')
c.put(2, 0, '        aaaaaaaaa        bbbbbbbb')
c.put(3, 0, '0       aaaaaaaaa   1    bbbbbbbb')
c.put(6, 0, '>   S                                 G')
c.put(7, 0, '#############XXXXXXX#########XXXXXXX####')
stage('a3-09', c.text(), '0 > 1', wide=True)
