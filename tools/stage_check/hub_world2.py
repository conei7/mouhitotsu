# ワールド2のマップ部屋を書き出し、扉ごとに届くかどうかと要るものを自動探索で調べる
# 使い方: python tools/stage_check/hub_world2.py Assets/Maps/World2
#
# 部屋の作り
# - 左の床: 前のワールドへの扉（P）と 2-1・2-2 の扉。何も要らない。
#   箱は扉から離して置く。箱を跳び越えるときに扉の前に立たなくて済む。
# - 通路の上は、天井まで届く壁（c）でふさがっている。開けるボタンは通路の中にあり、箱にしか押せない。
#   左の段の上の右スイッチで箱を送ると、箱が通路で左スイッチ（重力を戻す）とボタンを踏み、崖の下で止まる。
# - 壁の向こうの床: 2-3・2-4 の扉。箱に押させないと行けない。
# - 崖の上: 2-5・2-6 の扉。さらに箱を足場にしないと上がれない。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
###########################
#              c          #
#              c          #
#              c       D D#
#              c      #####
#              c      #####
#>         #####      #####
##  P D DSB X<2X D D  #####
###########################'''.strip('\n')

assert len(set(len(r) for r in HUB.split('\n'))) == 1, '行の長さが揃っていない'
out = sys.argv[1]
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
hub_doors.main(path)
