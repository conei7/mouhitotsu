# 形 平行な通路
# 気づく 箱の通った後には長い跳びを縮める屋根が出る。
# 選ぶ 箱で屋根を出し、頭を当てる区間を選ぶ。
# やる 右へ箱を走らせて二つの溝の上に屋根を作り、頭上のトゲより低く渡る。
# 素直な手 屋根が無いと大きな弧が頭上のトゲに届く。
# 星 (22, 7)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a4-06'] = [(22, 7)]
c = Canvas(22, 10)
c.put(1, 0, '   B             0')
c.put(2, 0, '######################')
c.put(3, 0, '                  a')
c.put(4, 0, '         XXX      a')
c.put(5, 0, '                  a')
c.put(6, 0, '      kkXXX  kkXXXa')
c.put(7, 0, '                  a')
c.put(8, 0, '>   S             a G')
c.put(9, 0, '#######XX#####XX######')
stage('a4-06', c.text(), '> 0 >', wide=False)
