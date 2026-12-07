# 形 縦井戸
# 気づく 無重力で通り抜けた扉を閉じると自分だけが上の区画に残る。
# 選ぶ 次の戸を開ける前にどちら側に立つか選ぶ。
# やる 宙のボタンで下の戸を開き、奥のボタンで上の出口を開けて天井へ飛ぶ。
# 素直な手 手前にとどまると切り替わった床が頭上をふさぐ。
# 星 (2, 15)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a5-04'] = [(2, 15)]
c = Canvas(16, 22)
c.put(0, 0, '           G')
c.put(6, 0, '####bbbb########')
c.put(7, 0, '        XXXX')
c.put(9, 0, '               X')
c.put(10, 0, '           1   X')
c.put(11, 0, '               X')
c.put(12, 0, '               X')
c.put(13, 0, 'XXXXXX     XXXXX')
c.put(14, 0, '#######aaaa#####')
c.put(18, 0, '   0')
c.put(21, 0, '^   S')
stage('a5-04', c.text(), '0 ^ 1', wide=True)
