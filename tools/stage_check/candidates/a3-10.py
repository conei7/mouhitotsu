# 形　二段の谷
# 気づく　最初の谷を越す跳びは、次に降りる床を出す機会にもなる。
# 選ぶ　小島に着くだけの弧と、鍵をかすめて着く弧を見分ける。
# やる　右重力で最初の谷を跳び、空中の鍵で次の橋を出して渡る。
# 素直な手　下からボタンを押さずに飛ぶと次の踏み切りがトゲのまま残る。
# 星　(49, 8)。右の壁の (52.1, 7.3) 付近から走って跳ぶと取れる。寄り道は3.44秒。
from stagekit import Canvas, each_needed
import stars
stars.STARS['a3-10'] = [(49, 8)]
c = Canvas(52, 8)
c.put(2, 0, '                              XXX          XX')
c.put(3, 0, '                   0')
c.put(6, 0, '>   S                  kkkkkkkk     G')
c.put(7, 0, '#########XXXXXXXX####XXXXXXXXXXXX#############XX####')
stage('a3-10', c.text(), '> 0', wide=True)
each_needed('a3-10', MAPS['a3-10'], {'platform 1': [(6, 23, 30)]})
