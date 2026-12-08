# 形　天井の低い横穴
# 気づく　長い溝を越すには、助走より先に頭上の戸を開ける。
# 選ぶ　天井を外してから跳ぶ溝と、低いままくぐるトゲを見分ける。
# やる　左壁の鍵と床の右スイッチを使い、頭上を空けて長い溝へ跳ぶ。
# 素直な手　戸の下で右に跳んでも頭を打ち、溝まで届かない。
# 星　(17, 8)。右の壁の (20.1, 7.5) 付近から走って跳ぶと取れる。寄り道は3.06秒。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a3-01'] = [(17, 8)]
c = Canvas(48, 8)
c.put(0, 0, '                    aaaaaaaaaaaaa')
c.put(1, 0, '                    aaaaaaaaaaaaa        XXX')
c.put(2, 0, '      XX            aaaaaaaaaaaaa')
c.put(3, 0, '               0    aaaaaaaaaaaaa')
c.put(6, 0, '               >  S                           G')
c.put(7, 0, '###XX#######################XXXXXXXX###XXX######')
stage('a3-01', c.text(), '0 >', wide=True)
