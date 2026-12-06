# ワールド4（重力とボタンと箱）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world4.py Assets/Maps/World4
#
# 部屋の作り（2026-12-06 に作り直した。前の部屋は扉が隣り合って並んでいた）
# - 下の階: ワールド3への扉（P）・初めの場所・箱・4-1 が床にある。4-2 は右の低い天井の上。
#   右と左のスイッチは床の上に浮かべた。どちらも床から跳んで届く。
#   左右の壁と浮いた2つの台に 4-3〜4-8。左の台と左の壁は左スイッチ、右の台と右の壁は右スイッチで傾けて登る。
# - 右下は高さ1マスのトンネルで、入口の床にトゲが3つ、奥にボタン（0）がある。
#   天井が低いので跳び越せない。箱はトゲを通り抜けるので、右へ傾けて箱を送ると、奥のボタンを押す。
# - 上の階: 4-9・4-10 と、関所（=）に囲まれた N。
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
#    D        D   = N#
#aa#######  ##########
#                    #
#D                  D#
#    D         D     #
#   ###       ###    #
#D                  D#
#                    #
#       >   <    D   #
#              #######
#P S  B  D     XXX  0#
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

# 4-5・4-7 は左、4-6・4-8 は右。4-9・4-10 は両方のスイッチとボタン（箱に押させる）
expected = [set()] * 4 + [{'<'}, {'>'}, {'<'}, {'>'}, {'>', '<', '0'}, {'>', '<', '0'}]
ok &= hub_doors.expect_needs(opened, expected)

# 箱が無いと、ボタンを押せず上の階へ行けない
lines = search.load(opened).split('\n')
height = len(lines)
no_box = [list(r.replace('B', ' ')) for r in lines]
for r in no_box:
    for i, c in enumerate(r):
        if c in 'DNP':
            r[i] = ' '
no_box[height - 1 - 11][5] = 'G'
sol, _, _ = search.search('\n'.join(''.join(r) for r in no_box))
print('door 9 without the box: %s' % ('not reachable ok' if sol is None else 'REACHABLE NG'))
ok &= sol is None
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
