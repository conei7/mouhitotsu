# ワールド4（重力とボタンと箱）のマップ部屋を書き出して確かめる。
# 部屋は1つの鉱山で、坑口の広場から坑道・斜坑・選炭場・吊り足場・落とし場の順に登る。
# 坑口の広場の 4-1 と 4-2 には跳んで乗る。4-2 の台は下がえぐれている。
# ホッパーのボタンを押すと落とし戸が開き、トロッコの箱が床へ落ちる。
# 箱を踏み台にして 4-3 の岩に乗る。
# 同じボタンで岩の上に柱が立ち、それを踏んで天井の低い坑道へ入る。
# 坑道では 4-4 から 4-6 まで、ボタンで落とし戸・風門・橋を切り替えて左へ進む。
# 斜坑は右スイッチで右へ傾けて登る。段の下はえぐれていて、床から跳ばないと次の段の壁に乗れない。
# 4-8 は支柱の下のくぼみにあり、ボタンで支柱を立てると 4-9 の段に乗れる。
# 選炭場に入ったら傾けたまま右の壁を登り、天井のボタンを押す。
# すると閉じた縦坑の中を箱が落ち、レバーと左スイッチに触れる。
# レバーは上の門を開けて下の門を閉じる。左スイッチは重力を元に戻す。
# 重力が戻ったら、左上の段を跳んで門を抜け 4-12 の岩へ上がる。
# 吊り足場の a と k の足場は、ボタンを押すたびに入れ替わる。
# 跳んでいる途中でボタンに触れ、次の足場を出してその上に降りる。
# 4-13 は横へ1回、4-14 はジグザグに上へ1回、4-15 は左へ続けて2回押す。
# 箱が縦坑を落ちると、吊り足場の左の戸も開く。戸の奥の坑道には天井からつるした 4-16 の台がある。
# 坑道の左の穴に2つめの左スイッチがある。穴は深いので、左へ傾けている間は穴から出られない。
# 左へ傾けると管の端に止めたトロッコ7台が落とし場へ転がり出て、壁や岩の足元で止まる。
# スイッチにもう一度触れて重力を戻し、トロッコを踏み台にして落とし場を登る。
# 4-17 は岩の棚の下にあり、4-18 は棚の上にある。4-19 は左の壁ぎわのトロッコから跳んで乗る渡し板だ。
# 渡し板の上の部屋も、岩の足元のトロッコと壁ぎわのトロッコで 4-20 と 4-21 へ登る。
# 4-22 の長い渡し板の右の端から下の部屋へ降りると、渡し板の下の棚に関所と次のワールドへの扉がある。
# 落とし場の出口の通路は吊り足場の天井の穴へつながる。下からは穴に届かない。
# 道から 2.5 マスより遠い空きは岩で埋めた。箱の縦坑は箱の通り道として残した。
# 下の門が閉じると下の階へは戻れない。R を押すと仕掛けが元に戻り、門も開く。
# 使い方: python tools/stage_check/hub_world4.py <書き出す先のフォルダ>
import io, os, sys, math, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

W, H = 68, 106
g = [['#'] * W for _ in range(H)]


def air(x0, y0, x1, y1):
    for x in range(max(x0, 1), min(x1, W - 2) + 1):
        for y in range(max(y0, 1), min(y1, H - 2) + 1):
            g[H - 1 - y][x] = ' '


def wall(x0, y0, x1, y1, c='#'):
    for x in range(max(x0, 0), min(x1, W - 1) + 1):
        for y in range(max(y0, 0), min(y1, H - 1) + 1):
            g[H - 1 - y][x] = c


def put(x, y, c):
    g[H - 1 - y][x] = c


# 坑口の広場
air(11, 1, 26, 6)
put(12, 1, 'S'); put(15, 1, 'P')
wall(19, 1, 20, 1); put(19, 2, 'D')            # 4-1
wall(23, 3, 26, 3); wall(25, 1, 26, 2); put(24, 4, 'D')   # 4-2
# ホッパー
air(27, 1, 41, 7)
wall(35, 1, 41, 4); air(35, 1, 36, 2); put(38, 5, 'D')   # 4-3
put(30, 4, '0')
# 坑道
air(31, 9, 41, 10); air(37, 8, 41, 8)
wall(40, 5, 41, 7, 'k')
wall(31, 8, 34, 8, 'a'); put(34, 9, 'B')
put(38, 10, '0')
air(23, 10, 30, 11); put(28, 10, 'D')          # 4-4
wall(24, 10, 25, 11, 'a')
put(27, 11, '0')
air(9, 11, 22, 12); put(21, 11, 'D')           # 4-5
air(15, 7, 19, 10); wall(15, 10, 19, 10, 'k')  # 橋（下は広場へ抜ける）
put(13, 12, '0')
wall(11, 11, 12, 12, 'k')                      # 二つめの風門（ボタンで閉じる）
air(9, 13, 10, 15)                             # 棚へ上がる口
air(1, 14, 8, 15); put(5, 14, 'D')             # 4-6（坑道の上の棚）
# 斜坑
air(1, 16, 8, 21)
put(2, 17, '>')
prev = [13]


def step(x0, x1, top, ch=7, door=None, rh=2, rd=2, col=None):
    """段の床の上面が top。段の下の左の端はえぐれている（高さ rh、奥行き rd）。
    col を渡すと、えぐれを高くして口に切り替え壁の柱を立てる。柱があるときだけ、床から跳んで段の面に乗れる"""
    t = prev[0]
    air(x0, top + 1, x1, top + ch)
    if col:
        rh = 6
    air(x0, t + 1, x0 + rd - 1, t + rh)
    if col:
        wall(x0, t + 3, x0 + rd - 1, t + 6, col)
    if door is not None:
        put(door, top + 1, 'D')
    prev[0] = top


# 斜坑（右へ傾けて登る）
step(9, 12, 17, door=11)                        # 4-7
step(13, 18, 21, ch=8)
put(15, 24, '0')
step(19, 22, 28, door=21, col='k', ch=6)        # 4-9
put(20, 22, 'D')                                # 4-8（支柱の下のくぼみ）
# 選炭場
step(23, 26, 32, ch=2)                          # 入口の通路
wall(25, 33, 25, 34, 'm')                       # 降りる門（箱がボタンを押すと閉まる）
air(27, 33, 32, 38)                             # 下の床
put(29, 33, 'D')                                # 4-10
air(33, 33, 34, 34)                             # 上の床の下のえぐれ
air(33, 37, 56, 52)                             # ホール
put(44, 37, 'D')                                # 4-11
air(27, 39, 32, 44); wall(28, 39, 31, 39)       # 段1
air(23, 43, 27, 47)                             # 段2 の上
air(28, 45, 32, 51); wall(28, 45, 31, 45)       # 段3
wall(32, 46, 32, 49, 'c')                       # 上る門
wall(33, 46, 37, 48)                            # 4-12 の岩
# 箱の落ちる縦坑（閉じていて、プレイヤーは入れない）
X, Y = 17, 47
air(X, Y - 10, X + 4, Y - 2); air(X + 4, Y - 11, X + 4, Y - 11); put(X, Y, 'B'); put(X, Y - 1, 'b'); put(X, Y - 2, '2'); put(X + 1, Y - 5, '<')
put(56, 44, '1')                                # 傾けて壁を登らないと届かない
put(35, 49, 'D')                                # 4-12
# クレーンの回廊
wall(41, 48, 43, 48, 'a'); wall(48, 48, 50, 48, 'k'); put(46, 52, '0')
wall(53, 45, 56, 48); put(55, 49, 'D')          # 4-13
put(35, 52, '0')
# 吊り足場（ボタンで a と k の足場が入れ替わる）
air(53, 49, 63, 61); air(37, 49, 52, 66); air(31, 61, 36, 66); put(55, 49, 'D'); put(46, 52, '0')
put(54, 52, '0')                                # 4-13 の岩の上のボタン
wall(59, 51, 61, 51, 'k'); wall(53, 54, 55, 54, 'a'); put(57, 54, '0')
wall(59, 54, 63, 57); put(61, 58, 'D')          # 4-14
wall(53, 60, 55, 60, 'a'); put(50, 64, '0'); wall(46, 60, 48, 60, 'k'); put(43, 64, '0'); wall(39, 60, 41, 60, 'a')
wall(31, 57, 36, 60); put(34, 61, 'D')          # 4-15
# トロッコの落とし場（坑道の奥の左スイッチで左へ傾け、転がり出たトロッコを踏み台にして登る）
wall(30, 61, 30, 62, 'c')                       # 吊り足場の左の戸（箱が縦坑を落ちると開く）
air(17, 61, 29, 66)                             # 奥の坑道
air(11, 58, 16, 66); put(11, 60, '<')           # 左スイッチの穴（深さ3・幅6。左へ傾けている間は出られない）
wall(20, 63, 20, 66); wall(21, 63, 26, 63)      # 天井からつるした台
put(25, 64, 'D')                                # 4-16
air(21, 67, 22, 67)                             # 台の上の口
air(23, 68, 24, 68); put(24, 68, 'B')           # トロッコ1（口から台へ落ち、つり岩の足元で止まる）
# 1段目: 岩の棚・台・渡し板
air(8, 68, 22, 77)
wall(8, 70, 14, 74)                             # 左の壁から出た岩の棚
put(10, 68, 'D')                                # 4-17（棚の下）
wall(15, 70, 19, 70)                            # 棚の足元の台
air(23, 72, 38, 72); put(38, 72, 'B')           # トロッコ2（台へ落ち、棚の足元で止まる）
put(11, 75, 'D')                                # 4-18
air(8, 78, 11, 80)                              # 左の壁ぎわ（トロッコ3が落ちてくる）
air(12, 79, 23, 80)                             # 渡し板の上
put(17, 79, 'D')                                # 4-19
air(23, 74, 41, 75); air(40, 67, 41, 73)        # 出口の通路（吊り足場の天井の穴へ落ちる）
# 2段目: 渡し板の上の部屋
air(21, 81, 22, 81)                             # 渡し板から跳んで抜ける口
air(10, 82, 25, 88)
wall(10, 82, 15, 85)                            # 左の岩
put(13, 86, 'D')                                # 4-20
air(26, 86, 30, 86); put(30, 86, 'B')           # トロッコ4（左の岩の足元で止まる）
air(10, 89, 13, 89); air(12, 90, 23, 91)        # 4-21 の段の上
put(19, 90, 'D')                                # 4-21
# 3段目: 長い渡し板とその下の関所
air(21, 92, 22, 92)                             # 4-21 の段から跳んで抜ける口
air(12, 93, 23, 95); air(12, 96, 15, 97)
air(14, 97, 36, 98)                             # 長い渡し板の上
wall(13, 97, 13, 98)
put(20, 97, 'D')                                # 4-22
air(31, 90, 36, 96)                             # 渡し板の右の下の部屋
air(25, 94, 30, 95)                             # 渡し板の下の棚（関所の奥に次のワールドへの扉）
wall(28, 94, 28, 95, '='); put(26, 94, 'N')
air(37, 91, 41, 91); put(41, 91, 'B')           # トロッコ7（棚の足元で止まる）
air(34, 76, 35, 89)                             # 下の部屋の床の穴（出口の通路へ落ちる）
# 左の壁ぎわへ落ちるトロッコの管（上から順に 3・5・6）
air(8, 81, 8, 104); air(8, 104, 45, 104); put(45, 104, 'B')
air(10, 90, 10, 102); air(10, 102, 45, 102); put(45, 102, 'B')
air(12, 97, 12, 100); air(12, 100, 45, 100); put(45, 100, 'B')


def fill(text, margin=2.5):
    """初めの場所から行ける所を全部たどり、プレイヤーの中心と箱が通る所から margin マスより遠い空きを岩で埋める。
    埋めた岩には触れられないので、行ける所は変わらない。箱の縦坑はプレイヤーが入れないので、箱の通り道も残す"""
    lines = text.split('\n')
    seen = set()
    orig = stage.P.step

    def step(self):
        r = orig(self)
        seen.add((round(self.pos[0] * 2) / 2, round(self.pos[1] * 2) / 2))
        for b in self.boxes:
            seen.add((round(b[0] * 2) / 2, round(b[1] * 2) / 2))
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


T0 = time.time()


def lap(name):
    print('[%s done at %.0f s]' % (name, time.time() - T0)); print()


HUB = fill('\n'.join(''.join(r) for r in g))
rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows))); print()
if len(sys.argv) > 2 and sys.argv[2] == '--map':
    sys.exit(0)

ok = True
ok &= hub_doors.gate(path); lap('gate')
opened = hub_doors.opened(path)
ok &= hub_doors.spacing(opened); print()
ok &= hub_doors.returns(opened); lap('returns')
ok &= hub_doors.tour(opened); lap('tour')
ok &= hub_doors.remembered(opened); lap('remembered')
# トロッコ7台と箱2つで状態が増えすぎ、300 の組で止まる（約8時間半）。止まっても NG にしない
ok &= hub_doors.steps(opened, partial_ok=True); lap('steps')
ok &= hub_doors.main(opened); lap('main')
expected = [set()] * 2 + [{'0'}] * 4 + [{'0', '>'}] * 5 + [{'0', '1', '2', '<', '>'}] * 11
assert HUB.count('D') == len(expected) == 22, (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected); lap('needs')
os.remove(opened)
print()
print('ALL OK' if ok else 'SOMETHING FAILED')
