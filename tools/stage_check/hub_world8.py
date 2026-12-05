# ワールド8（無重力）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れることを確かめる
# 使い方: python tools/stage_check/hub_world8.py Assets/Maps/World8
#
# 部屋の作り
# - 左の床: 前のワールドへの扉（P）と 8-1・8-2 の扉。何も要らない。
# - 右の壁の低い所: 8-3・8-4 の扉。壁のつけ根の右スイッチで傾けて、壁を歩いて上がる。
# - 右の壁の高い所: 8-5・8-6 の扉。途中の出っ張り（a）を、左の壁の上のボタン（0）で引っ込める。
#   左の壁は、つけ根の左スイッチで傾けて上がる。
# - 天井: 8-7〜8-10 の扉と、次のワールドへの扉（N）。床のかご（b）の中の上スイッチで浮く。
#   かごを開けるボタン（1）は右の壁のいちばん上にある。出っ張りを引っ込めないと届かない。
#
# 部屋で R を押すかやられると、重力も仕掛けも初めに戻るので、床へ落ちる。囲いは無いので歩いて戻れる。
# 面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。確かめるのは hub_doors.remembered。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
######################
#     D D D D  N    1#
#                   D#
#                    #
#                   D#
#0                 aa#
#                   D#
#                    #
#                   D#
#                    #
#                    #
#          bbb       #
#<PS D D   b^b      >#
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

# 扉ごとに、要るものが決めたとおりかを見る
lines = search.load(path).split('\n')
height = len(lines)
doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
items = [(x, height - 1 - r, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in '<>^v' or '0' <= c <= '9']


def needs(door):
    def variant(drop=None):
        out_rows = []
        for r, line in enumerate(lines):
            y = height - 1 - r
            row = ''
            for x, c in enumerate(line):
                if c in 'DNP':
                    c = 'G' if (y, x) == door else ' '
                elif drop == (x, y):
                    c = ' '
                row += c
            out_rows.append(row)
        return '\n'.join(out_rows)
    found = set()
    for (x, y, c) in items:
        sol, _, _ = search.search(variant((x, y)))
        if sol is None:
            found.add(c)
    return found


expected = [set(), set(), {'>'}, {'>'}, {'>', '<', '0'}, {'>', '<', '0'}] + [{'>', '<', '0', '1', '^'}] * 4
for i, door in enumerate(doors):
    got = needs(door)
    good = got == expected[i]
    ok &= good
    print('door %2d needs %-12s %s' % (i + 1, ' '.join(sorted(got)) or 'nothing', 'ok' if good else 'NG (expected %s)' % ' '.join(sorted(expected[i]))))

print()
ok &= hub_doors.spacing(path)
print()
print('ALL OK' if ok else 'SOMETHING FAILED')
