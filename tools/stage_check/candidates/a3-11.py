# 形 切り替える天井
# 気づく 天井の高さが二通りあり、高く跳ぶ区間がボタン一つで入れ替わる。
# 選ぶ 手前の長い溝を越すまでは奥の低い天井を残す。
# やる 壁のボタンで最初の天井を開き、島の壁側で同じ番号を押して次の天井を開く。
# 素直な手 両方の溝を同じ状態で進むと片方で頭を打つ。
# 星 (7, 8)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a3-11'] = [(7, 8)]
c = Canvas(43, 8)
c.put(0, 0, '       aaaaaaaaaa      XX  kkkkkkkkk')
c.put(1, 0, ' XX    aaaaaaaaaa          kkkkkkkkk')
c.put(2, 0, '       aaaaaaaaaa          kkkkkkkkk')
c.put(3, 0, '0      aaaaaaaaaa     0    kkkkkkkkk')
c.put(6, 0, '>   S                                    G')
c.put(7, 0, '#############XXXXXXX###########XXXXXXX#####')
stage('a3-11', c.text(), '>', wide=True)
