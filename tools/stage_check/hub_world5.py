# ワールド5（無重力と全部）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・歩くだけで扉どうしを行き来できないことを確かめる
# 使い方: python tools/stage_check/hub_world5.py <書き出す先のフォルダ>
#
# 部屋の作り（2026-12-09 に作り直した。24×28 で、一画面を超えるのでカメラがプレイヤーを追う）
# 前の部屋は扉が床や壁に並び、同じ面を歩くだけで次の扉へ行けた。作者に「意味が無い」と言われたので、
# どの扉も、そこから歩くだけ（跳ばない・スイッチもボタンも使わない）ではほかの扉へ届かない形にした。
# 扉は低い順に面が付く。同じ高さは左から。部屋は3つの階に分かれ、上の階ほど後の面になる。
# - 下の階（y=1〜8）: 初めの場所と P は高さ1の段の上。5-1 は右の高さ1の台の上で、1回跳べば届く。
#   床の上に上スイッチ（^）を浮かべた。真下から跳んで触れると無重力になり、そのまま天井の穴を抜けて中の階へ飛んでいく。
#   5-2 は左の浮いた台の右の面、5-3 は右の浮いた台の左の面、5-4 は右の壁、5-5 は天井。どれも無重力で跳んで届く。
#   斜めに跳んでスイッチに触れれば、下の階に残ったまま無重力になる。中の階から穴を落ちてきても無重力のまま。
# - 中の階（y=10〜17）: 上スイッチで飛んでくると、まん中の浮いた台の下の 5-6 に着く。
#   5-7 は左の台の下の面、5-9 は左の台の上の面、5-8 は右の台の右の面、5-10 は右の壁、5-11 は左の壁の上。
#   台の上の面へは、天井から下へ跳んで降りる。
# - 上の階（y=19〜26）: 左右の壁に 5-12・5-14。まん中の浮いた台の下に 5-13、上に 5-15。
#   左上と右上の隅は切り替え壁（a）の小部屋で、5-16・5-17 がある。外のボタン（0）は宙に浮いていて、無重力で跳んで触れる。
#   小部屋の中にもボタンを置いた。中で R を押すと小部屋は閉じるので、中のボタンで開けて出る。
# - 階の間の床には2マスの穴が2つずつある。重力があれば、穴から下の階へ落ちて戻れる。
# - 扉はどれも、浮いた台の面・壁の高い所・天井にある。床に扉は無い。重力があると扉の前から下へ落ち、落ちた先の床から扉へは跳ばないと届かない。
#   無重力でも、扉のある面は外の角か穴で切れていて、壁や天井を歩き回るだけでは次の扉へ着かない。
# - 最後のワールドなので、次のワールドへの扉（N）と関所は置いていない。ワールドを足すときは、関所で囲んで置く。
#
# 部屋で R を押すかやられると、重力も仕掛けも初めに戻るので、床へ落ちる。
# 面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。確かめるのは hub_doors.remembered。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
########################
#D  a              a  D#
#  0a           0  a0  #
#   a      D       a   #
#aaaa      ##      aaaa#
#          ##          #
#D          D         D#
#                      #
#                      #
#######  ####  #########
#D                     #
#    D                D#
#   ###                #
#   ###                #
#    D    ###    ###D  #
#          D     ###   #
#                      #
#                      #
##########  ###  #######
#            D         #
#  ##D            D## D#
#  ##              ##  #
#                      #
#         ^            #
#                      #
#P S   D               #
####  ###              #
########################'''.strip()


def walk_only(path, zero_g=False):
    """扉の前から歩くだけで（跳ばない・スイッチもボタンも使わない）、ほかの扉へ届かないかを調べる。
    スイッチとボタンは消して、切り替え壁は初めの状態のまま探す。足場の端から落ちるのは歩くうちに入れる。
    落ちる途中で扉の前を通っても届いたと数える。初めの場所（S）からは P へ歩いてよく、面の扉へは届かないこと。
    zero_g=True のときは無重力で、面から離れない歩き（外の角で放り出されない歩き）だけで調べる"""
    lines = search.load(path).splitlines()
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    links = sorted(((height - 1 - r, x, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in 'NP'))
    start = [(height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'S']
    names = ['door %d' % (i + 1) for i in range(len(doors))] + [c for (_, _, c) in links] + ['S']
    spots = doors + [(y, x) for (y, x, _) in links] + start
    trace = []
    step = stage.P.step

    def traced(p):
        step(p)
        trace.append(p.pos)

    stage.P.step = traced
    ok = True
    try:
        for i, spot in enumerate(spots):
            rows = []
            for r, line in enumerate(lines):
                y = height - 1 - r
                rows.append(''.join(('S' if (y, x) == spot else ' ') if c in 'DNPS' else
                                    (' ' if c in '<>^vB' or '0' <= c <= '9' else c) for x, c in enumerate(line)))
            world = search.World('\n'.join(rows))
            p = search.P(world)
            if zero_g:
                p.sec = [0.0, 1.0]
                # 無重力では扉の前に浮いたままになるので、扉の付く面（RuntimeMapLoader.FindDoorBase と同じ順）へ寄せる
                for d in [(0, -1), (0, 1), (-1, 0), (1, 0)]:
                    cell = (world.start[0] + d[0], world.start[1] + d[1])
                    if cell in world.solid or cell in world.toggle:
                        p.v = (float(d[0]), float(d[1]))
                        break
            del trace[:]
            first = search.settle(p)
            todo = [first] if first is not None else []
            seen = {search.key(first)} if first is not None else set()
            while todo:
                a = todo.pop()
                for act in [('walk', -1), ('walk', 1)]:
                    mark = len(trace)
                    b = search.apply(a, act)
                    if b is None:
                        continue
                    if zero_g and any(e[0] in ('walkoff', 'lost') for e in b.log):
                        del trace[mark:]
                        continue
                    k = search.key(b)
                    if k not in seen:
                        seen.add(k)
                        todo.append(b)
            hit = set()
            for (px, py) in trace:
                for j, (y, x) in enumerate(spots):
                    if j != i and abs(px - x) < 0.9 and abs(py - y) < 0.9:
                        hit.add(j)
            if names[i] == 'S':
                bad = sorted(names[j] for j in hit if j < len(doors))
            else:
                bad = sorted(names[j] for j in hit if names[j] != 'S')
            ok &= not bad
            print('walk from %-7s at (%d,%d): %s' % (names[i], spot[1], spot[0], 'REACHES ' + ', '.join(bad) if bad else 'no other door'))
    finally:
        stage.P.step = step
    return ok


rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows))); print()

ok = True
ok &= hub_doors.gate(path)
print()
opened = hub_doors.opened(path)
print('walk only, gravity as at the start:')
ok &= walk_only(opened)
print()
print('walk only, zero gravity, staying on the surface:')
ok &= walk_only(opened, zero_g=True)
print()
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

# 5-1 は跳ぶだけ。5-2〜5-15 は上スイッチ（無重力）。5-16・5-17 は上スイッチとボタン
expected = [set()] + [{'^'}] * 14 + [{'0', '^'}] * 2
assert HUB.count('D') == len(expected) == 17, (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
