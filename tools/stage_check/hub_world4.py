# ワールド4（重力とボタンと箱）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world4.py Assets/Maps/World4
#
# 部屋の作り（2026-12-06 に作り直した。2026-12-07 に面を足して扉を12個にし、同じ日に15個にした。部屋の大きさは 22×14 のまま）
# 扉は低い順に面の順で並ぶ。同じ高さは左から。
# - 下の階: ワールド3への扉（P）・初めの場所・箱・4-1・4-2 が床にある。
#   右と左のスイッチは床の上に浮かべた。どちらも床から跳んで届く。
#   床から2マス上に 4-3〜4-5。4-3 は左の壁、4-4・4-5 は右の低い天井の上。
#   左右の壁の低い所に 4-6・4-7。ここまでの7つは床から跳んで届く。
#   浮いた2つの台と左右の壁の高い所に 4-8〜4-11。左の台と左の壁は左スイッチ、右の台と右の壁は右スイッチで傾けて登る。
# - 右下は高さ1マスのトンネルで、入口の床にトゲが3つ、奥にボタン（0）がある。
#   天井が低いので跳び越せない。箱はトゲを通り抜けるので、右へ傾けて箱を送ると、奥のボタンを押す。
# - 上の階: 4-12〜4-15 と、関所（=）に囲まれた N。穴の左に2つ、右に2つ。
#   上の階の床の左の端は切り替え壁（a）でふさいである。箱にボタンを押させて開け、左へ傾けて左の壁を登る。
# - 上の階の床のまん中に穴がある。下りるときは穴から落ちる。下から穴へは届かない。
# 箱のある部屋なので、面から戻ると仕掛けは初めに戻る（HubMemory は箱のある部屋を覚えない）。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#                 =  #
#   D  D     D  D = N#
#aa#######  ##########
#                    #
#D                  D#
#    D         D     #
#   ###       ###    #
#D                  D#
#                    #
#D      >   <    D  D#
#              #######
#P S  B  D  D  XXX  0#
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

# 4-1〜4-7 は何も要らない。4-8・4-10 は左、4-9・4-11 は右。4-12〜4-15 は両方のスイッチとボタン（箱に押させる）
expected = [set()] * 7 + [{'<'}, {'>'}, {'<'}, {'>'}] + [{'>', '<', '0'}] * 4
ok &= hub_doors.expect_needs(opened, expected)

# 箱が無いと、ボタンを押せず上の階へ行けない
lines = search.load(opened).split('\n')
height = len(lines)
no_box = [list(r.replace('B', ' ')) for r in lines]
for r in no_box:
    for i, c in enumerate(r):
        if c in 'DNP':
            r[i] = ' '
no_box[height - 1 - 11][4] = 'G'
sol, _, _ = search.search('\n'.join(''.join(r) for r in no_box))
print('door 12 without the box: %s' % ('not reachable ok' if sol is None else 'REACHABLE NG'))
ok &= sol is None
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
