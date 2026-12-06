# ワールド2（重力）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・文字が重ならないことを確かめる
# 使い方: python tools/stage_check/hub_world2.py Assets/Maps/World2
#
# 部屋の作り（2026-12-06 に作り直した）
# - 床: 初めの場所・前のワールドへの扉（P）・2-1・2-2。何も要らない。
# - 右スイッチと左スイッチは、床の上に浮かべてある。どの壁からでも床へ歩いて戻れば、どちらにも跳んで届く。
#   前の部屋は柱で左右に分けていたので、左を2つ入れたまま左へ戻ると、右へ戻れなくなっていた。
# - 左右の壁と浮いた2つの足場: 2-3〜2-8。どちらかのスイッチで傾けて、壁を歩いて登る。
#   2-3・2-4 は床から跳んでも届く。
# - 左の壁の上: 2-9・2-10。左スイッチが要る。
# - 次のワールドへの扉（N）は、右上の関所（=）に囲まれている。面を半分クリアすると関所が消え、右スイッチで右の壁を登って入る。
#
# 部屋で R を押すかやられると、重力は初めに戻る。面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#                =   #
#D               =  N#
#                ====#
#D                   #
#                    #
#D                  D#
#     D        D     #
#    ###      ###    #
#D                  D#
#                    #
#      >      <      #
#P S  D       D      #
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
ok &= hub_doors.gate(path)
print()
# ほかは関所が開いた後の部屋で確かめる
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

# 扉ごとに、要るスイッチが決めたとおりかを見る。2-3〜2-8 はどちらのスイッチでも届くので、片方を外しても届く
expected = [set()] * 8 + [{'<'}, {'<'}]
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
