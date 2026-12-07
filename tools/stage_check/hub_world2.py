# ワールド2（重力）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・文字が重ならないことを確かめる
# 使い方: python tools/stage_check/hub_world2.py Assets/Maps/World2
#
# 部屋の作り（2026-12-07 に扉を13個に増やした。面を3つ足したため）
# - 床: 初めの場所・前のワールドへの扉（P）・2-1〜2-3。何も要らない。
# - 右スイッチと左スイッチは、床の上に浮かべてある。どの壁からでも床へ歩いて戻れば、どちらにも跳んで届く。
#   前の部屋は柱で左右に分けていたので、左を2つ入れたまま左へ戻ると、右へ戻れなくなっていた。
# - 左右の壁の低い所と浮いた2つの足場: 2-4〜2-9。どちらかのスイッチで傾けて、壁を歩いて登る。
#   2-4・2-5 は床から跳んでも届く。
# - 左右の壁の高い所: 2-10〜2-13。その壁の側のスイッチが要る。
#   2-10・2-12・2-13 は左の壁で左スイッチ、2-11 は右の壁の関所の下で右スイッチ。
#   壁の扉は、下から7段目まではどちらのスイッチでも届く。8段目から上はその壁の側のスイッチでないと届かない。
# - 次のワールドへの扉（N）は、右上の関所（=）に囲まれている。面を半分クリアすると関所が消え、右スイッチで右の壁を登って入る。
#   2-11 で右の壁を登ることを先に覚える。
#
# 部屋で R を押すかやられると、重力は初めに戻る。面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#D               =   #
#                =  N#
#D               ====#
#                    #
#D                  D#
#                    #
#D    D        D    D#
#    ###      ###    #
#                    #
#D                  D#
#      >      <      #
#P S  D       D   D  #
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

# 扉ごとに、要るスイッチが決めたとおりかを見る。2-4〜2-9 はどちらのスイッチでも届くので、片方を外しても届く
expected = [set()] * 9 + [{'<'}, {'>'}, {'<'}, {'<'}]
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
