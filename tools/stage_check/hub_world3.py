# ワールド3（重力とボタン）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world3.py Assets/Maps/World3
#
# 部屋の作り（2026-12-06 に作り直した）
# - 下の階: ワールド2への扉（P）・初めの場所・3-1・3-2 が床にある。
#   右と左のスイッチは床の上に浮かべた。どの壁からでも床へ戻れば、どちらにも跳んで届く。
#   左右の壁と浮いた2つの台に 3-3〜3-8。どちらかのスイッチで傾けて、壁を登る。3-3・3-4 は床から跳んでも届く。
# - 上の階: 3-9・3-10 と、関所（=）に囲まれた N。
#   上の階の床の左の端は切り替え壁（a）でふさいである。ボタン（0）は右の壁の上のほうにあり、右へ傾けて登ると踏む。
#   壁を開けたら左へ傾け、左の壁を登って上の階へ出る。
# - 上の階の床のまん中に穴がある。下りるときは穴から落ちる。下から穴へは届かない。
#   部屋で R を押すと切り替え壁は閉じるが、上の階からは穴から下りて戻れる。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#                 =  #
#                 =  #
#    D        D   = N#
#aa#######  ##########
#                   0#
#D                   #
#    D          D   D#
#   ###        ###   #
#D                  D#
#      >      <      #
#                    #
#P S   D      D      #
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

# 3-3〜3-8 はどちらのスイッチでも届く。3-9・3-10 はボタンと左スイッチが要る
expected = [set()] * 8 + [{'0', '<'}, {'0', '<'}]
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
