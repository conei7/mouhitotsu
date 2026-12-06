# ワールド5（無重力と全部）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れることを確かめる
# 使い方: python tools/stage_check/hub_world5.py Assets/Maps/World5
#
# 部屋の作り（2026-12-06 に作り直した。前の部屋は天井に扉が隣り合って並んでいた）
# - 床: ワールド4への扉（P）・初めの場所・5-1・5-2。
# - 床の上に左・上・右のスイッチを浮かべた。どれも床から跳んで届く。上だけを入れると無重力になる。
#   左は左の壁の近く、右は右の壁の近くに置く。横のスイッチと上を入れると重力が真横になり、その側の壁に張り付く。
#   壁から跳べば同じスイッチに触れて無重力に戻る。まん中に置くと、壁から届かずに閉じ込められる。
# - 左右の壁に 5-3〜5-6。低い2つは床から跳んで届く。高い2つは傾けて壁を登る。
# - 天井から下がった2つの台の下に 5-7・5-8。無重力にして、真下からまっすぐ跳ぶ。
# - 天井の左右の隅に 5-9・5-10。切り替え壁（a）の囲いの中にある。囲いを開けるボタン（0）は天井にあり、無重力で跳んで触れる。
#   囲いの中にも同じボタンを置いた。中で R を押すと囲いが閉じるので、中のボタンで開けて出る。外からは囲いが閉じている間は届かない。
# - 最後のワールドなので、次のワールドへの扉（N）と関所は置いていない。ワールドを足すときは、天井のまん中に関所で囲んで置く。
#
# 部屋で R を押すかやられると、重力も仕掛けも初めに戻るので、床へ落ちる。
# 面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。確かめるのは hub_doors.remembered。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#D a###0       ###a D#
# 0a D          D a0 #
#aaa              aaa#
#                    #
#                    #
#D                  D#
#                    #
#                    #
#D                  D#
#  <       ^      >  #
#                    #
#P S  D         D    #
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
opened = hub_doors.opened(path)
ok &= hub_doors.main(opened)
print()
ok &= hub_doors.returns(opened)
print()
ok &= hub_doors.spacing(opened)
print()
ok &= hub_doors.tour(opened)
print()
ok &= hub_doors.remembered(opened)
print()

# 5-7・5-8 は上スイッチ（無重力）、5-9・5-10 は上スイッチとボタン
expected = [set()] * 6 + [{'^'}, {'^'}, {'0', '^'}, {'0', '^'}]
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
