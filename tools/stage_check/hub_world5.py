# ワールド5（無重力と全部）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れることを確かめる
# 使い方: python tools/stage_check/hub_world5.py <書き出す先のフォルダ>
#
# 部屋の作り（2026-12-10 に作り直した。36×71 で、カメラはプレイヤーを追う）
# 前の部屋は同じ形の階を3つ重ねていた。作者にマンションのような部屋は面白くないと言われたので作り直した。
# 部屋を1つの岩にして、その中を下から上へ登る道を掘った。場所ごとに無重力の使い方を変える。
# 扉は低い所から順に面へ割り当てるので、道は扉の順に上へ進む。
# - 発着場（5-1・5-2）: 初めの場所で重力がある。5-1 は低い岩の上、5-2 は浮いた棚の上にある。跳んで乗る。
#   床の上に上スイッチが浮いている。真下から跳んで触れると無重力になり、天井の穴を抜けて洞へ上がる。
# - 浮き岩の洞（5-3〜5-6）: 形の違う岩が浮く広い洞。扉のある面の真向かいへ回り、まっすぐ跳んで渡る。
#   5-3 は穴の真上の岩の下にあり、浮いて上がるとそこに着く。5-4 は薄い板の上、5-5 は右の岩の左の面にある。
#   5-6 は左の壁の横穴の奥にある。横穴の前の浮いた板の上を歩いて端から出ると、横穴へまっすぐ飛び込む。
# - 割れ目（5-7〜5-10）: 洞の右上から左上へ折れて登る細い縦穴。幅と高さは1つずつ違う。
#   扉は壁の奥行き2マスのくぼみにあり、左右の壁に互い違いに並ぶ。
#   壁を歩いてもくぼみの口で放り出されて中へは入れない。向かいの壁でくぼみの高さに合わせ、まっすぐ跳び込む。
#   くぼみは下の床から4マス以上高くして、重力があるときは跳んでも届かない。
# - 切り替えの間（5-11〜5-13）: 割れ目から窓を抜けて入る。切り替え壁の仕切りが部屋を左右に分ける。
#   5-11 は右の浮いた台の上にある。宙のボタンを押すと仕切りが開く。
#   奥の左の壁のくぼみ（5-12）と天井のくぼみ（5-13）へは、仕切りを開けてから跳ぶ。
#   ボタンを押すと、煙突の底の初めは開いている切り替え壁が閉じる。屋根裏へ行くにはもう一度押して開ける。
# - 屋根裏（5-14〜5-17）: 煙突に2つめの上スイッチがある。触れると上が2つになって重力が上を向き、屋根裏の天井へ落ちる。
#   天井を床にして、逆さまの台と段を右へ跳んで渡る。台と段は高さを変えてあり、歩いて下りても次の扉には乗らない。
#   煙突の上の半分は幅1マスで、出口に上スイッチがある。無重力で煙突を抜けると必ず触れるので、屋根裏に無重力では入れない。
#   煙突に飛び込むと出っ張りの下に着く。右へ歩いて出ると右の壁に移り、壁を歩いて登る。
# - 重力があるときは、どこからでも下へ落ちて発着場へ戻る。仕切りの奥と屋根裏からは一方通行の床（U）の縦穴を落ちる。
#   U は下からは抜けられないので、縦穴を逆に登って奥へは入れない。
# - 最後のワールドなので、次のワールドへの扉（N）と関所は置いていない。
# - 道から 2.5 マスより遠い空きは岩で埋める（fill）。R を押した後の落ちる道も埋めない。
#
# 部屋で R を押すかやられると、重力と仕掛けは初めに戻る。面から戻ると、入る前の仕掛けのまま扉の前に立つ（HubMemory.cs）。
import io, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

W, H = 36, 71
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


# 発着場（重力あり）
air(1, 1, 32, 6)
put(3, 1, 'S'); put(6, 1, 'P')
wall(11, 1, 12, 1); put(11, 2, 'D')                 # 5-1 低い岩
wall(27, 3, 30, 3); put(28, 4, 'D')                 # 5-2 浮いた棚
put(16, 4, '^')                                     # 上スイッチ（浮く）
air(15, 7, 17, 9)                                   # 浮いて上がる穴
air(22, 7, 23, 9)                                   # 洞から落ちて戻る穴
# 浮き岩の洞（無重力）
air(4, 10, 32, 24)
wall(14, 14, 18, 15); put(17, 13, 'D')              # 5-3 穴の上の岩の下
wall(7, 17, 10, 17); put(8, 18, 'D')                # 5-4 薄い板の上
wall(25, 19, 27, 21); put(24, 20, 'D')              # 5-5 右の岩の左の面
air(1, 22, 3, 23); put(1, 22, 'D')                  # 5-6 左の壁の横穴
wall(7, 22, 11, 22)                                 # 横穴と高さのそろった板
# 割れ目（無重力）。くぼみは奥行き2マス
air(26, 25, 30, 34)                                 # 1つめの縦穴
air(22, 33, 25, 43)                                 # 2つめ
air(16, 42, 21, 50)                                 # 3つめ
air(24, 26, 25, 27); put(24, 26, 'D')               # 5-7
air(31, 30, 32, 31); put(32, 30, 'D')               # 5-8
air(20, 37, 21, 38); put(20, 37, 'D')               # 5-9
air(22, 46, 23, 47); put(23, 46, 'D')               # 5-10
# 切り替えの間（ボタン）
air(3, 45, 14, 54)
air(15, 45, 15, 49)                                 # 割れ目への窓
for y in range(45, 55):
    put(8, y, 'a')                                  # 仕切り
put(11, 51, '0')
wall(10, 48, 12, 48); put(11, 49, 'D')              # 5-11 浮いた台の上
air(1, 51, 2, 52); put(1, 51, 'D')                  # 5-12 左の壁のくぼみ
air(4, 55, 5, 56); put(4, 56, 'D')                  # 5-13 天井のくぼみ
air(4, 25, 5, 44); put(4, 25, 'U'); put(5, 25, 'U')  # 仕切りの奥から洞へ落ちる縦穴
# 煙突と屋根裏（上を2つ重ねて重力が上を向く）
air(12, 55, 13, 56); air(13, 57, 13, 62); put(12, 55, 'k'); put(13, 55, 'k')
put(13, 61, '^')
air(11, 63, 34, 68)
wall(14, 63, 14, 66)                                # 煙突の口の縁
air(17, 51, 18, 62); put(17, 51, 'U'); put(18, 51, 'U')  # 屋根裏から割れ目へ落ちる縦穴
wall(16, 66, 18, 66); put(17, 65, 'D')              # 5-14
wall(23, 67, 24, 68); put(23, 66, 'D')              # 5-15
wall(29, 68, 30, 68); put(30, 67, 'D')              # 5-16
wall(32, 67, 32, 68); put(34, 68, 'D')              # 5-17


def fill(text, margin=2.5):
    """初めの場所と、R を押した後の各扉から行ける所を全部たどる。プレイヤーの中心が通る所から margin マスより遠い空きを岩で埋める。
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
        names, spots = hub_doors._places(lines)
        for spot in spots:
            first = search.settle(search.P(search.World(hub_doors._from(lines, spot))))
            if first is not None:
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


RAW = '\n'.join(''.join(r) for r in g)
HUB = RAW if len(sys.argv) > 2 and sys.argv[2] == 'raw' else fill(RAW)
rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
# 2026-12-26 に点の低い面を外したので、残す扉だけにする。上の番号は外す前のもの。部屋の形は変えていない
KEEP = [1, 2, 4, 7, 10, 12, 14, 17]
HUB = hub_doors.keep(HUB, KEEP)
rows = HUB.split('\n')
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows))); print()
if len(sys.argv) > 2 and sys.argv[2] in ('map', 'raw', '--map'):
    sys.exit(0)

ok = True
ok &= hub_doors.gate(path)
print()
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
ok &= hub_doors.remembered(opened, route=[r for i, r in enumerate([''] * 2 + ['^'] * 11 + ['^^'] * 4, 1) if i in KEEP])
print()

# 5-1・5-2 は何も要らない。5-3〜5-11 と屋根裏の 5-14〜5-17 は上スイッチ。仕切りの奥の 5-12・5-13 は上スイッチとボタン
expected = [set()] * 2 + [{'^'}] * 9 + [{'0', '^'}] * 2 + [{'^'}] * 4
expected = [e for i, e in enumerate(expected, 1) if i in KEEP]
assert HUB.count('D') == len(expected), (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
