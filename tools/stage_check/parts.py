# パーツ置き場（面の一覧のワールド6。マップ部屋は無い）の小さいマップを書き出して確かめる。2026-12-26
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/parts.py [--write]
# 面ではなく、仕掛け1つだけを触るための切り出し。星と飾りのトゲは置かない。面に育てるのは作者。
# 理由は docs/decisions/2026-12-26-点の低い面を外してパーツを残す.md にある。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, stagekit
stage.SPIKE_HALF = 0.3
search.SLOW_MOVES = True

ROOT = 'Assets/Maps/Parts/'
MAPS = {
    # 前の 5-17 から。最初は ^ で浮けばゴールへ跳べると思うが、実は帰り道の v でまた重くなる。天井を歩いてよけるか、v をもう一度踏む
    '1': '''
#############
# G #########
#   #########
#   #########
#   #########
#   #########
#   #########
#           #
#           #
#     v S ^ #
#############''',
    # 3-13 から。最初は橋を出せば渡って終わりだと思うが、実は橋を出すとゴールの戸も閉まる。橋は < を取りに行くためだけに使う
    '2': '''
####################
###                #
###                #
###                #
#Gk <         S   0#
#####kkkkkkkk#######
#####        #######
#####XXXXXXXX#######
####################''',
    # 4-12 から。最初は 0 を押して箱を落とすと思うが、実は先に < で傾けないと仕切りを越えない
    '3': '''
##############
#########B####
#########a####
#         ####
#         ####
#         ####
#         ####
#         ####
#         ####
#1     #  ####
##############
#          ###
#          ###
#          ###
# <  S 0  b G#
##############''',
}
# 詰んだら R でやり直す。箱のパーツは、箱を先に落とすと解けなくなるのが狙い
DEAD_OK = {'3'}

ok = True
for name, text in MAPS.items():
    text = text.strip('\n')
    path = ROOT + name + '.txt'
    if '--write' in sys.argv:
        os.makedirs(ROOT, exist_ok=True)
        io.open(path, 'w', encoding='utf-8', newline='\n').write(text)
    if io.open(path, encoding='utf-8').read().replace('\r', '') != text:
        print(path, 'が上の表と違う'); ok = False
    stagekit.check('parts ' + name, text, dead_ok=name in DEAD_OK, margin=True)
ok &= all(stagekit.results)
print('ALL OK' if ok else 'SOMETHING FAILED')
