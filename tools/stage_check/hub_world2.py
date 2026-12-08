# ワールド2（重力）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・文字が重ならないことを確かめる
# 使い方: python tools/stage_check/hub_world2.py Assets/Maps/World2
#
# 部屋の作り
# 扉は 2026-12-07 に13個へ増やした。2026-12-08 は16個へ増やした後、さらに3つ足して19個にした。面を足すたびに扉も足している。
# 部屋の大きさは 22×14 のまま。扉は低い順に面の順で並ぶ。同じ高さは左から。
# - 床: 初めの場所・前のワールドへの扉（P）・2-1〜2-4。何も要らない。
# - 右スイッチと左スイッチは、床の上に浮かべてある。どの壁からでも床へ歩いて戻れば、どちらにも跳んで届く。
#   前の部屋は柱で左右に分けていたので、左を2つ入れたまま左へ戻ると、右へ戻れなくなっていた。
# - 左右の壁のいちばん低い所: 2-5・2-6。床から跳んで届く。
# - 左右の壁の6段目と浮いた2つの足場: 2-7〜2-12。足場は幅5マスで、扉が2つずつ乗る。
#   どちらかのスイッチで傾けて、壁を歩いて登る。スイッチが1つも無いと届かない。
#   足場の外の端は壁から4マス離す。3マスに寄せると、壁の8段目の扉にどちらのスイッチでも届いてしまう。
# - 左右の壁の高い所: 2-13〜2-15・2-19。その壁の側のスイッチが要る。
#   2-13・2-15 は左の壁、2-14 は右の壁の関所の下。2-19 は左の壁のいちばん上の角にある。
#   下から7段目までの壁の扉はどちらのスイッチでも届く。8段目から上はその壁の側のスイッチでないと届かない。
# - 左上の棚: 2-16〜2-18。扉を19個へ増やしたとき（2026-12-08）に足した。左スイッチで左の壁を登り、壁から跳んで乗る。
#   棚は幅5マスで、左の足場の真上にある。棚と足場の間は5マスで、床と足場の間と同じ。
#   棚は左の壁から4マス離す。5マス離すと右スイッチでも届く。
#   棚の扉の上は1マスあける。天井のすぐ下に置くと、扉の文字が天井に重なる。
# - 次のワールドへの扉（N）は、右上の関所（=）に囲まれている。面を半分クリアすると関所が消え、右スイッチで右の壁を登って入る。
#   2-14 で右の壁を登ることを先に覚える。
#
# 部屋で R を押すかやられると、重力は初めに戻る。面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#D               =   #
#    D D D       =  N#
#D   #####       ====#
#                    #
#D                  D#
#                    #
#D    D D    D D    D#
#    #####  #####    #
#                    #
#D                  D#
#      >      <      #
#P S  D   D   D   D  #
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

# 扉ごとに、要るスイッチが決めたとおりかを見る。2-7〜2-12 はどちらのスイッチでも届くので、片方を外しても届く
expected = [set()] * 12 + [{'<'}, {'>'}] + [{'<'}] * 5
assert HUB.count('D') == len(expected) == 19, (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
