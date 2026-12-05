# ワールド6（重力とスイッチ）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・文字が重ならないことを確かめる
# 使い方: python tools/stage_check/hub_world6.py Assets/Maps/World6
#
# 部屋の作り
# - 床: 前のワールドへの扉（P）と 6-1・6-2 の扉。何も要らない。
# - 右の壁の低い所: 6-3・6-4 の扉。壁のつけ根の右スイッチで傾けて、壁を歩いて上がる。
# - 右の壁の高い所: 6-5・6-6 の扉。途中の出っ張り（a）を、左の壁のボタン（0）で引っ込める。
#   左スイッチは宙に浮いていて、下で跳ぶと入る。床に置くと、通るたびに切り替わってしまうため。
# - 左上の棚: 6-7〜6-10 の扉と、次のワールドへの扉（N）。棚の裏には立てないので、左の壁からは上がれない。
#   右の壁のいちばん上のボタン（1）で棚の先に柱（l）を出し、左を足して柱の右の面を上がる。
#
# 部屋で R を押すかやられると、重力も仕掛けも初めに戻るので、壁の扉からは床へ落ちる。
# 面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。確かめるのは hub_doors.remembered。
# 棚からは、右の端から歩いて降りる。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#D D D D  N         1#
###########         D#
#         l          #
#         l         D#
#         l        aa#
#         l         D#
#         l          #
#0        l         D#
#         l          #
#         l   <      #
#         l          #
#PS  D D  l         >#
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
ok &= hub_doors.remembered(path)
print()
ok &= hub_doors.spacing(path)
print()

# 扉は下の段の左から数える。床の2つ、右の壁の4つ、棚の4つの順
expected = [set(), set(), {'>'}, {'>'}, {'>', '<', '0'}, {'>', '<', '0'}] + [{'>', '<', '0', '1'}] * 4
ok &= hub_doors.expect_needs(path, expected)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
