# 形 飛び石
# 気づく 床を増やすボタンで同時に天井が生まれる。
# 選ぶ 短い弧で中継する場所を選ぶ。
# やる 右を入れ、側壁のボタンで谷に足場とひさしを出して跳び継ぐ。
# 素直な手 谷を一度に跳ぶと対岸まで届かない。
# 星 (3, 2)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a3-02'] = [(3, 2)]
c = Canvas(36, 9)
c.put(2, 0, '                    XXX')
c.put(3, 0, '               kkkkkk')
c.put(4, 0, '0')
c.put(7, 0, '>   S             kkkkkk          G')
c.put(8, 0, '##########XXXXXXXXXXXXXXXXXXXXXX####')
stage('a3-02', c.text(), '0 >', wide=True)
each_needed('a3-02', MAPS['a3-02'], {'platform 1': [(7, 18, 23)]})
