# ワールド2（重力）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・文字が重ならないことを確かめる
# 使い方: python tools/stage_check/hub_world2.py Assets/Maps/World2
#
# 部屋の作り
# - まん中の高い柱が、部屋を左右に分ける。跳んでは越えられない。重力を傾けて柱の面を歩いて越える。
# - 左の床: 前のワールドへの扉（P）と 2-1・2-2。何も要らない。右スイッチは柱のつけ根にある。
# - 右の床と右の壁: 2-3〜2-6 と次のワールドへの扉（N）。右を足して柱を越える。
# - 柱の上: 2-7・2-8。
# - 左の壁: 2-9・2-10。右の部屋の左スイッチで左へ傾け、柱を右の面から越えて、左の壁まで落ちる。
#   初めの場所から行くと右が入ったままなので、左を2つ足す。左スイッチが2つあるのはそのため。
#
# 部屋で R を押すかやられると、重力は初めに戻る。右の部屋からは、左スイッチ1つで柱を越えて戻れる。
# 面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。確かめるのは hub_doors.remembered。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#                    #
#D                   #
#                   N#
#D                   #
#        D  D        #
#        ####       D#
#        ####        #
#        ####       D#
#        ####        #
#        ####       D#
#        ####        #
#PS D D >####D < <  >#
######################'''.strip()

rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
assert len(rows[0]) + len(rows) <= 36, 'too big for the whole-room camera'
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()

ok = True
ok &= hub_doors.main(path)
print()
ok &= hub_doors.returns(path)
print()
ok &= hub_doors.spacing(path)
print()
ok &= hub_doors.tour(path)
print()
ok &= hub_doors.remembered(path)
print()

# 扉ごとに、要るスイッチが決めたとおりかを見る。左スイッチは2つあるので、片方を外しても届く扉がある
expected = [set(), set(), {'>'}, {'>'}, {'>'}, {'>'}, {'>'}, {'>'}, {'>', '<'}, {'>', '<'}]
ok &= hub_doors.expect_needs(path, expected)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
