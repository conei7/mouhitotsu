# ワールド3（重力とボタン）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world3.py Assets/Maps/World3
#
# 部屋の作り（2026-12-06 に作り直した。扉は 2026-12-07 に13個、2026-12-08 に16個まで増やした。2026-12-08 に19個へ増やした）
# 部屋の大きさは 22×14 のまま。壁・台・スイッチ・ボタンは動かさず、扉だけを足した。
# - 扉は低い順に面へ割り当てる。同じ高さなら左から。高さの順が遊ぶ順になる。
# - 下の階: ワールド2への扉（P）・初めの場所・3-1〜3-5 が床にある。
#   右と左のスイッチは床の上に浮かべた。どの壁からでも床へ戻れば、どちらにも跳んで届く。
#   左の壁に下から 3-6・3-8・3-12、右の壁に 3-7・3-11、浮いた2つの台に 3-9・3-10。
#   どちらかのスイッチで傾けて、壁を登る。低い扉は床から跳んでも届く。
#   まん中に台を足すと、そこから上の階の穴へ届いてしまう。足す扉は床と上の階に置いた。
# - 上の階: 3-13〜3-19 と、関所（=）に囲まれた N。穴の左に4つ、右に3つ。扉は1マスおき。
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
#  D D D D  D D D = N#
#aa#######  ##########
#                   0#
#D                   #
#    D          D   D#
#D  ###        ###   #
#                   D#
#D     >      <      #
#                    #
#P S   D D D  D  D   #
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

# 3-1〜3-5 は床にある。3-6〜3-12 はどちらのスイッチでも届く。3-13〜3-19 はボタンと左スイッチが要る
expected = [set()] * 12 + [{'0', '<'}] * 7
assert HUB.count('D') == len(expected) == 19, (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
