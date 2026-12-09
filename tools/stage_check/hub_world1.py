# ワールド1（何もなし）のマップ部屋を書き出し、扉に届くこと・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world1.py <書き出す先のフォルダ>
#
# 部屋の作り（2026-12-10 に作り直した）
# 前の部屋は同じ形の段を左右に積んだだけで、作者にマンションのようだと言われた。
# 部屋を1つの洞くつにして、その中を Z の形に登る道を掘った。仕掛けは無く、跳ぶことだけで進む。
# 次の扉へ行く跳び方を、扉ごとに変えた。どの扉からも歩くだけでは後の扉へ行けない。
# 扉は低い所から順に面へ割り当てるので、道は扉の順に上へ進む。部屋は 47×40 で、カメラはプレイヤーを追う。
# - 草地（1-1・1-2）: 初めの場所。1-1 は低い岩の上で、1-2 は高さ2の台の上にある。どちらも S からすぐ跳んで乗れる。
# - トゲの穴（1-3）: 台の右に幅4のトゲの穴がある。跳び越した先の棚に 1-3 がある。
# - 段（1-4）: 棚の右に高さ3の段が2つある。跳んで登ったいちばん上に 1-4 がある。
# - 低い天井（1-5）: 段の上から左へ、天井の低い通路に入る。幅3の穴を跳び越す。落ちても1つ下の段に戻るだけ。
# - 洞（1-6）: 通路の左は高い洞になっている。浮いた岩を3つ跳んで登る。
# - 谷（1-7）: 洞の右の崖から、トゲの谷を右へ大きく跳ぶ。崖は向こう岸より1マス高く、谷の幅は6ある。
# - 右の段と屋根（1-8）: 谷の向こうの段を2つ登り、左上の張り出しへ跳び戻る。張り出しから左へ降りると谷の部屋の屋根に着く。
#   屋根には下からは届かない。
# - 切れ込み（1-9）: 屋根の左は天井が低い。くぐった先の切れ込みから上の通路へ跳んで登る。
# - 柱（1-10）: 上の通路の左にトゲの穴が2つある。間の柱に跳び移り、頂に着く。
# - 次のワールドへの扉（N）は頂の右上の棚にあり、関所（=）がふさぐ。面を半分クリアすると消える。
# - 落ちたりトゲに当たったりしても、1つ前の扉のあたりへ戻るだけにした。
# - 道から離れた空きは岩で埋める（fill）。プレイヤーの通る所から 2.5 マスより遠い所。
#
# 部屋で R を押すかやられると、最後に入った扉の前に立つ。仕掛けが無いので、面から戻っても同じ。
import io, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

W, H = 47, 40
g = [['#'] * W for _ in range(H)]


def air(x0, y0, x1, y1):
    for x in range(max(x0, 1), min(x1, W - 2) + 1):
        for y in range(max(y0, 1), min(y1, H - 2) + 1):
            g[H - 1 - y][x] = ' '


def wall(x0, y0, x1, y1):
    for x in range(max(x0, 0), min(x1, W - 1) + 1):
        for y in range(max(y0, 0), min(y1, H - 1) + 1):
            g[H - 1 - y][x] = '#'


def put(x, y, c):
    g[H - 1 - y][x] = c


def spikes(x0, x1, y):
    for x in range(x0, x1 + 1):
        put(x, y, 'X')


# 草地（左下）。S の右に低い岩（1-1）と高さ2の台（1-2）
air(1, 1, 10, 5); air(10, 1, 13, 7)
put(2, 1, 'S')
wall(5, 1, 7, 1); put(6, 2, 'D')                     # 1-1 低い岩
wall(10, 1, 13, 2); put(11, 3, 'D')                  # 1-2 台
# トゲの穴と、その先の棚
air(14, 1, 17, 7); spikes(14, 17, 1)
air(18, 4, 26, 8); put(20, 4, 'D')                   # 1-3 棚
# 段。高さ3を2つ
air(27, 7, 30, 12)                                   # 1つめの段の上
air(31, 10, 35, 14); put(33, 10, 'D')                # 1-4 2つめの段
# 天井の低い通路（左へ）。段の上の穴は幅3
air(15, 10, 26, 12); wall(27, 9, 27, 9)
wall(19, 10, 21, 10); put(20, 11, 'D')               # 1-5 通路のこぶ
# 洞と浮いた岩
air(1, 10, 14, 12); air(1, 13, 10, 21); air(5, 22, 10, 22)
wall(8, 12, 10, 12)                                  # 1つめの岩
wall(1, 15, 4, 15)                                   # 左の壁の棚
wall(6, 18, 8, 18); put(7, 19, 'D')                  # 1-6 3つめの岩
# 崖とトゲの谷と、向こう岸の部屋
wall(11, 13, 19, 20); air(9, 21, 19, 24)             # 崖（向こう岸より1マス高い）
air(20, 17, 25, 25); spikes(20, 25, 16)              # 谷（幅6）
air(26, 20, 35, 25); put(28, 20, 'D')                # 1-7 向こう岸
# 右の段と張り出し。張り出しから左へ降りると屋根
air(36, 23, 41, 27); air(42, 26, 45, 30); air(29, 27, 41, 30)
wall(36, 28, 39, 28)                                 # 張り出し
air(23, 27, 33, 28); put(31, 27, 'D')                # 1-8 屋根（谷の部屋の天井）
# 屋根の左の低い天井と切れ込み。上の通路へ登る
air(23, 27, 25, 33); air(11, 30, 22, 33); put(18, 30, 'D')   # 1-9 上の通路
# 2つのトゲの穴と間の柱と頂
spikes(11, 13, 29); spikes(5, 7, 29)
air(1, 30, 10, 37)
wall(8, 29, 10, 31)                                  # 柱
wall(1, 29, 4, 32); put(2, 33, 'D')                  # 1-10 頂
# 次のワールドへの扉。頂の右上の棚にあり、関所がふさぐ
wall(6, 35, 11, 35); wall(11, 36, 11, 37); put(9, 36, 'N')
for y in (36, 37):
    put(6, y, '=')


def fill(text, margin=2.5):
    """初めの場所から行ける所を全部たどり、プレイヤーの中心が通る所から margin マスより遠い空きを岩で埋める。
    埋めた岩には触れられないので、行ける所は変わらない"""
    lines = text.split('\n')
    seen = set()
    orig = stage.P.step

    def step(self):
        r = orig(self)
        seen.add((round(self.pos[0] * 2) / 2, round(self.pos[1] * 2) / 2))
        return r
    stage.P.step = step
    try:
        opened = text.replace('=', ' ').split('\n')
        names, spots = hub_doors._places(opened)
        first = search.settle(search.P(search.World(hub_doors._from(opened, spots[-1]))))
        hub_doors._explore_from(first)
    finally:
        stage.P.step = orig
    near = set()
    r = int(math.ceil(margin)) + 1
    for (px, py) in seen:
        for dx in range(-r, r + 1):
            for dy in range(-r, r + 1):
                cx = int(round(px)) + dx; cy = int(round(py)) + dy
                if abs(cx - px) <= margin and abs(cy - py) <= margin:
                    near.add((cx, cy))
    height = len(lines)
    return '\n'.join(''.join('#' if c == ' ' and (x, height - 1 - row) not in near else c for x, c in enumerate(line))
                     for row, line in enumerate(lines))


def _near(q, spot):
    return abs(q.pos[0] - spot[1]) < 0.9 and abs(q.pos[1] - spot[0]) < 0.9


def walks(path):
    """初めの場所とどの扉の前からも、歩くだけ（跳ばない）では後の扉と N に触れないかを調べる。
    前の扉へ歩いて戻るのはよい。この部屋に仕掛けは無いので、跳ぶことがワールド1の仕掛けになる。
    hub_doors.steps は跳ぶだけで届く扉を NG にするので、この部屋では使わない"""
    lines = search.load(path).splitlines()
    names, spots = hub_doors._places(lines)
    door_count = sum(1 for n in names if n.startswith('door '))
    ok = True
    for i, spot in enumerate(spots):
        if names[i] == 'N':
            continue
        start = search.settle(search.P(search.World(hub_doors._from(lines, spot))))
        if start is None:
            print('from %-7s: CANNOT STAND' % names[i])
            ok = False
            continue
        after = i if i < door_count else -1
        later = [j for j in range(door_count) if j > after] + [j for j, n in enumerate(names) if n == 'N']
        states = hub_doors._without_mechanics(start, False)
        hit = sorted(set(j for q in states for j in later if _near(q, spots[j])))
        if hit:
            ok = False
            print('from %-7s: WALKS TO %s' % (names[i], ', '.join(names[j] for j in hit)))
    print('walking only: ' + ('no later door is reachable from any door or S' if ok else 'NG'))
    return ok


def _goal_map(lines, start, goal, change=None):
    """start に S、goal に G を置き、ほかの扉を消したマップ。change は {(x, y): 文字} で、そのマスを置き換える"""
    change = change or {}
    height = len(lines)
    rows = []
    for r, line in enumerate(lines):
        y = height - 1 - r
        rows.append(''.join(('S' if (y, x) == start else 'G' if (y, x) == goal else ' ') if c in 'DNPS'
                            else change.get((x, y), c) for x, c in enumerate(line)))
    return '\n'.join(rows)


def no_traps(path):
    """初めの場所から行ける立ち位置のどこからも、1-1 の扉へ戻れるか（落ちたら抜け出せない穴が無いか）"""
    lines = search.load(path).splitlines()
    names, spots = hub_doors._places(lines)
    total, dead, example = search.dead_ends(_goal_map(lines, spots[-1], spots[0]))
    print('standing states: %d, trapped: %d%s' % (total, dead, '' if not dead else ' e.g. at (%.1f,%.1f)' % example.pos))
    return dead == 0


def margin(path):
    """トゲの当たりを0.15マス広げても、初めの場所から全部の扉と N へ届くか（踏み切りに余裕があるか）"""
    lines = search.load(path).splitlines()
    names, spots = hub_doors._places(lines)
    stage.SPIKE_HALF = 0.45
    try:
        bad = [names[j] for j in range(len(spots) - 1)
               if search.search(_goal_map(lines, spots[-1], spots[j]))[0] is None]
    finally:
        stage.SPIKE_HALF = 0.3
    print('spikes 0.15 larger: ' + ('every door is still reachable' if not bad else 'CANNOT REACH ' + ', '.join(bad)))
    return not bad


def each_needed(path, parts):
    """足場を1つずつ外し、その先の扉へ届かなくなるかを見る。外しても届く足場は飾りなので置かない。
    parts は (名前, {(x, y): 置き換える文字}, 扉の番号)。外すときは空きにし、乗れなくするときは上にトゲを置く"""
    lines = search.load(path).splitlines()
    names, spots = hub_doors._places(lines)
    ok = True
    for name, change, door in parts:
        sol = search.search(_goal_map(lines, spots[-1], spots[door - 1], change))[0]
        good = sol is None
        ok &= good
        print('without %-26s door %2d is %s' % (name + ':', door, 'not reachable ok' if good else 'REACHABLE NG'))
    return ok


def cells(x0, y0, x1, y1, c=' '):
    return dict(((x, y), c) for x in range(x0, x1 + 1) for y in range(y0, y1 + 1))


HUB = fill('\n'.join(''.join(r) for r in g))
rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows))); print()
assert HUB.count('D') == 10, HUB.count('D')

ok = True
ok &= hub_doors.gate(path)
print()
# ほかは関所が開いた後の部屋で確かめる
opened = hub_doors.opened(path)
ok &= walks(opened)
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
ok &= no_traps(opened)
ok &= margin(opened)
print()
# 置いた足場はどれも要る。外すとその先の扉へ届かない
ok &= each_needed(opened, [
    ('the first step', cells(27, 4, 30, 6), 4),
    ('the first floating rock', cells(8, 12, 10, 12), 6),
    ('the ledge on the left wall', cells(1, 15, 4, 15), 6),
    ('the right step', cells(36, 20, 41, 22), 8),
    ('the upper right step', cells(42, 23, 45, 25), 8),
    # 張り出しは天井でもある。上の段から左へ跳ぶと頭を打ち、屋根へは届かない。張り出しに乗らないと屋根へ行けない
    ('standing on the overhang', cells(36, 29, 39, 29, 'X'), 8),
    ('the pillar', cells(8, 29, 10, 31), 10),
])
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
