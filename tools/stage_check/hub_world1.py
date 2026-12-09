# ワールド1（何もなし）のマップ部屋を書き出し、扉に届くこと・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world1.py Assets/Maps/World1
#
# 扉は下にあるものから順に 1, 2, 3... と面を割り当てる（同じ高さなら左から）。
# 部屋の作り（2026-12-09 に作り直した。仕掛けは無い。跳ぶだけで登っていく）
# 前の部屋は同じ床に扉が並び、歩くだけで次の扉へ行けた。今の部屋は、どの扉からも歩くだけではほかの扉へ行けない。
# 部屋は 17×32 で、一画面に収めない。カメラがプレイヤーを追う。
# - 扉はどれも、高さ1の縁で囲んだくぼみにある。縁を跳び越えて入り、跳び越えて出る。
# - 床: 初めの場所（S）と、左右の壁ぎわのくぼみに 1-1・1-2。どちらも S から1回跳べば入れる。
# - 3マス上がるごとに段が左右に互い違いにあり、段の壁側にくぼみが付く。1-3 は右、1-4 は左、と交互に上がる。
#   段を跳んで登り、縁を跳び越えてくぼみに入る。左右の段は1マス離れていて、真上に段を重ねない。
# - 次のワールドへの扉（N）はいちばん上の右のくぼみにある。縁の上を関所（=）が天井までふさぐ。面を半分クリアすると消える。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, hub_doors

HUB = '''
#################
#           =   #
#           =   #
#           # N #
#        ########
#               #
# D #           #
########        #
#               #
#           # D #
#        ########
#               #
# D #           #
########        #
#               #
#           # D #
#        ########
#               #
# D #           #
########        #
#               #
#           # D #
#        ########
#               #
# D #           #
########        #
#               #
#           # D #
#        ########
#               #
# D #   S   # D #
#################
'''.strip('\n')


def _spots(lines):
    """面の扉（D）と前後のワールドへの扉（P・N）。名前と (y, x)"""
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    links = sorted(((height - 1 - r, x, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in 'NP'))
    names = ['door %d' % (i + 1) for i in range(len(doors))] + [c for (_, _, c) in links]
    return names, doors + [(y, x) for (y, x, _) in links]


def _near(q, spot):
    return abs(q.pos[0] - spot[1]) < 0.9 and abs(q.pos[1] - spot[0]) < 0.9


def walk_only(path):
    """どの扉の前からも、歩くだけ（跳ばない）ではほかの扉へ行けないかを調べる。この部屋に仕掛けは無い"""
    lines = search.load(path).splitlines()
    names, spots = _spots(lines)
    ok = True
    for j, spot in enumerate(spots):
        start = search.settle(search.P(search.World(hub_doors._from(lines, spot))))
        seen = {search.key(start)}
        queue = [start]
        head = 0
        while head < len(queue):
            p = queue[head]; head += 1
            for act in (('walk', -1), ('walk', 1)):
                r = search.apply(p, act)
                if r is not None and search.key(r) not in seen:
                    seen.add(search.key(r))
                    queue.append(r)
        reach = sorted(set(i for r in queue for i, s in enumerate(spots) if i != j and _near(r, s)))
        if reach:
            ok = False
            print('from %-7s: WALKS TO %s' % (names[j], ', '.join(names[i] for i in reach)))
    print('walking only: ' + ('no door reaches another door' if ok else 'NG'))
    return ok


out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
# 2026-12-09 から一画面に収めない（幅と高さの合計が36を超える）。カメラがプレイヤーを追う
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows))); print()

assert HUB.count('D') == 10, HUB.count('D')
ok = hub_doors.gate(path)
print()
opened = hub_doors.opened(path)
ok = walk_only(opened) and ok
print()
ok = hub_doors.main(opened) and ok
ok = hub_doors.returns(opened) and ok
ok = hub_doors.remembered(opened) and ok
ok = hub_doors.spacing(opened) and ok
ok = hub_doors.tour(opened) and ok
print()

# 段はどれも要る。段を1つ外すと、その上の扉に届かない
height = len(rows)
base = search.load(opened).split('\n')
steps = [(y, (9, 11) if (y // 3) % 2 == 1 else (5, 7)) for y in range(3, 28, 3)]
for (y, (x0, x1)) in steps:
    grid = [list(r) for r in base]
    for x in range(x0, x1 + 1):
        grid[height - 1 - y][x] = ' '
    above = [(height - 1 - r, x) for r, line in enumerate(base) for x, c in enumerate(line) if c in 'DN' and height - 1 - r > y]
    target = min(above)
    for r in grid:
        for i, c in enumerate(r):
            if c in 'DNP':
                r[i] = ' '
    grid[height - 1 - target[0]][target[1]] = 'G'
    sol, _, _ = search.search('\n'.join(''.join(r) for r in grid))
    print('without the step at y=%d: the door at (%d,%d) is %s' % (y, target[1], target[0], 'not reachable ok' if sol is None else 'REACHABLE NG'))
    ok = sol is None and ok
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
