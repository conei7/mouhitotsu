# ワールド2（重力）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world2.py <書き出す先のフォルダ>
#
# 部屋の作り（2026-12-09 の夜に作り直した）
# 作者に「同じ形の区画を並べたマンションのような部屋は、手間が増えるだけで面白くない」と言われた。
# 部屋を1つの岩山にして、その中を Z の形に登る道を掘った。場所ごとに地形と重力の使い方を変える。
# 扉は低い所から順に面へ割り当てるので、道は扉の順に上へ進む。部屋は 80×86 で、カメラはプレイヤーを追う。
# - 草地（2-1・2-2）: 初めの場所。2-1 は低い岩、2-2 はかさの張り出した岩の上。跳んで乗る。
#   右に傾けても、かさの下で止まり、2-2 へ歩いては登れない。
# - 大きな段（2-3〜2-8）: 右上がりの段。どの段も4マス以上あり、跳んでも届かない。
#   2-2 の岩から浮いた右スイッチへ跳び込むと右に傾き、段の壁が坂になる。
#   段の上の端には張り出しがあり、歩いて登ると下で止まる。跳び越して次の段へ乗る。
#   段の幅と張り出しの長さは段ごとに変えた。2-5 は細い塔の上。2-8 はいちばん上の高台。
# - 折り返し: 高台の上に左スイッチが2つ浮いている。2つとも入れると、右スイッチと打ち消して左へ傾く。
# - 谷（2-9〜2-12）: 高台の左は深い谷で、浮いた岩が左上へ並ぶ。左に傾けたまま跳ぶと左上へ飛び、岩の右の面に乗る。
#   谷の左は崖で、面のくぼみに 2-12 がある。崖の下はえぐれていて、谷の底から崖を歩いて登れない。
#   谷の底から右の穴へ落ちると、段へ戻る。
# - 尾根（2-13〜2-19）: 崖の上から左上へ。きのこの木と張り出しのある段を越え、浮いた岩を3つ渡って頂（2-19）に着く。
#   頂の岩の下もえぐれていて、尾根の床から頂へ歩いては登れない。
# - 次のワールドへの扉（N）は頂の上の小さな棚にあり、関所（=）が両側をふさぐ。
# - 道から離れた空きは岩で埋める（fill）。プレイヤーの通る所から 2.5 マスより遠い所。
#
# 部屋で R を押すかやられると、重力は初めに戻る。面から戻ると、入る前の重力のままその面の扉の前に立つ（HubMemory.cs）。
import io, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

W, H = 80, 86
OX = 22   # 草地・段・谷の x のずらし
RX = 10   # 尾根の x のずらし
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


def tread(x0, x1, top, ch=7):
    """段の床の上面が top（立つ高さ top+1）。上へ ch マスを掘る"""
    air(x0, top + 1, x1, top + ch)


# 草地（左下）
air(1 + OX, 1, 19 + OX, 8)
put(3 + OX, 1, 'S'); put(6 + OX, 1, 'P')
wall(10 + OX, 1, 11 + OX, 1); put(10 + OX, 2, 'D')                      # 2-1 岩
wall(16 + OX, 1, 16 + OX, 2); wall(15 + OX, 3, 17 + OX, 3); put(16 + OX, 4, 'D')  # 2-2 きのこ岩
put(19 + OX, 6, '>')
# 右上がりの段（右に傾けると坂。段の上の張り出しで止まる）
air(20 + OX, 1, 24 + OX, 4)                                        # 台の下
tread(20 + OX, 24 + OX, 7, 6)                                      # 台の上: 2-3
put(22 + OX, 8, 'D')
tread(25 + OX, 30 + OX, 11); wall(23 + OX, 12, 24 + OX, 12); put(28 + OX, 12, 'D')    # 2-4 広い段
tread(31 + OX, 33 + OX, 15, 6); wall(29 + OX, 16, 30 + OX, 16); put(32 + OX, 16, 'D')    # 2-5 細い塔
tread(34 + OX, 39 + OX, 19); wall(33 + OX, 20, 33 + OX, 20); put(37 + OX, 20, 'D')    # 2-6 長い張り出し
tread(40 + OX, 44 + OX, 23); wall(38 + OX, 24, 39 + OX, 24); put(42 + OX, 24, 'D')    # 2-7
tread(45 + OX, 56 + OX, 27, 8); wall(43 + OX, 28, 44 + OX, 28); put(51 + OX, 28, 'D')  # 2-8 高台
put(47 + OX, 32, '<'); put(53 + OX, 31, '<')                       # 折り返し: 左を2つ
# 谷と浮いた岩（左に傾けて左上へ。岩の右の面に跳びついて登る）
air(25 + OX, 31, 44 + OX, 52)
air(41 + OX, 25, 42 + OX, 30)                                              # 谷の底から段へ落ちる口
air(20 + OX, 31, 24 + OX, 33)                                              # 崖の下はえぐれていて、底から崖を登れない
wall(39 + OX, 30, 40 + OX, 34); put(39 + OX, 35, 'D')                           # 2-9 浮いた岩
wall(33 + OX, 39, 36 + OX, 39); wall(35 + OX, 36, 36 + OX, 38); put(34 + OX, 40, 'D')   # 2-10 T字の岩
wall(30 + OX, 42, 31 + OX, 45); put(30 + OX, 46, 'D')                           # 2-11 細い岩
# 崖: 谷の左の壁。面にくぼみの扉、上にかさ
air(24 + OX, 50, 24 + OX, 51); put(24 + OX, 50, 'D'); wall(25 + OX, 49, 26 + OX, 49)                            # 2-12 崖のくぼみ
wall(25 + OX, 52, 25 + OX, 52)                                             # 崖の上のかさ
# 尾根（左上がり。左に傾けると坂）。崖の上から左へ
air(2, 53, 39 + RX, 84)
put(33 + RX, 53, 'D')                                            # 2-13 崖の上
wall(29 + RX, 53, 29 + RX, 55); wall(29 + RX, 56, 31 + RX, 56)   # きのこの木
wall(2, 53, 28 + RX, 53); put(26 + RX, 54, 'D')                  # 2-14
wall(2, 54, 20 + RX, 57); wall(21 + RX, 58, 22 + RX, 58); put(18 + RX, 58, 'D')   # 2-15 張り出しのある段
wall(24, 62, 26, 63); put(25, 64, 'D')                           # 2-16 浮いた岩
wall(19, 65, 20, 68); put(19, 69, 'D')                           # 2-17 細い岩
wall(11, 72, 14, 73); put(12, 74, 'D')                           # 2-18 平たい岩
wall(2, 61, 8, 74); wall(2, 75, 10, 77); put(6, 78, 'D')        # 2-19 頂。上が張り出し、下はえぐれている
# 次のワールドへの扉。頂の上の小さな棚にあり、関所で囲む
wall(2, 81, 5, 81); put(3, 82, 'N')
for y in (82, 83, 84): put(2, y, '='); put(5, y, '=')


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


HUB = fill('\n'.join(''.join(r) for r in g))
rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
# 2026-12-26 に点の低い面を外したので、残す扉だけにする。上の番号は外す前のもの。部屋の形は変えていない
KEEP = [1, 3, 4, 5, 6, 8, 9] + list(range(11, 20))
HUB = hub_doors.keep(HUB, KEEP)
rows = HUB.split('\n')
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows))); print()
if '--map' in sys.argv:
    sys.exit(0)

ok = True
ok &= hub_doors.gate(path)
print()
# ほかは関所が開いた後の部屋で確かめる
opened = hub_doors.opened(path)
ok &= hub_doors.steps(opened)
print()
ok &= hub_doors.main(opened)
print()
ok &= hub_doors.returns(opened)
print()
ok &= hub_doors.spacing(opened)
print()
ok &= hub_doors.tour(opened)
print()
ok &= hub_doors.remembered(opened, route=[r for i, r in enumerate([''] * 2 + ['>'] * 6 + ['<<>'] * 11, 1) if i in KEEP])
print()

# 扉ごとに、要るスイッチが決めたとおりかを見る。
# 草地（2-1・2-2）は何も要らない。段（2-3〜2-8）は右スイッチ。谷と尾根（2-9〜2-19）は右と左の両方
expected = [set()] * 2 + [{'>'}] * 6 + [{'<', '>'}] * 11
expected = [e for i, e in enumerate(expected, 1) if i in KEEP]
assert HUB.count('D') == len(expected), (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
