# ワールド3（重力とボタン）のマップ部屋を書き出す。
# 扉に届くこと・要るもの・戻れること・関所が N をふさぐことを確かめる。
# 使い方は次のとおり。
# python tools/stage_check/hub_world3.py <書き出す先のフォルダ>
#
# 部屋の作り（2026-12-10 に上の半分を作り直した）
#
# 同じ形の区画を並べた部屋は、作者に面白くないと言われた。
# 部屋を1つの岩山にして、下の洞窟から頂の N まで登る道を掘った。
# 部屋は 64×115 で、カメラはプレイヤーを追う。
# 下の草地と洞窟は傾けずに遊ぶ。棚の左スイッチで左へ傾けた後は、傾けたまま上へ登る。
# 仕掛けは左スイッチ1つとボタンの0番・1番だけ。
# 傾けると床と右を向いた面に立てる。左の壁は歩いて登れるが、天井と4マスのひさしで止まる。
#
# - 草地（3-1・3-2）: 低い小山と高い段に扉がある。跳べば届く。
# - 洞窟（3-3・3-4）: 床に深い穴があり、穴の底にボタンの1番がある。宙に浮いた0番を押すと、穴に橋が架かる。
#   3-3 は橋を渡った先の岩の上にある。3-4 は柱の奥にある。柱は1番で消える。
#   柱の奥にも1番があり、閉じ込められずに出られる。
# - 上の棚（3-5）: 1番で柱を消すと、3-4 の上の天井も開く。そこから上の棚へ跳び、左へ歩くと 3-5 がある。
# - 細い縦穴: 棚の左の角に左スイッチがある。傾けると縦穴の壁を歩いて登れる。
# - 広間（3-6〜3-8）: 3-6 は床にある。3-7 は左の壁から張り出した岩の上にある。
#   0番を押すと宙に岩が現れ、その上に 3-8 がある。
# - 煙突（3-9）: 広間の左の煙突を登る。0番が入っていると、煙突にふたが出て通れない。煙突の上の床に 3-9 がある。
# - 背の高い部屋（3-10・3-11）: 左の壁を登ると、4マスのふたで止まる。
#   3-10 は右に浮いた岩の上にある。岩の上の0番でふたを消す。
#   ふたの上まで登り、右の仕切りに付いた棚へ跳ぶと 3-11 がある。
# - 低いトンネルの橋（3-12・3-13）: 部屋を登りきった縁に 3-12 がある。
#   割れ目の橋は2つの半分でできている。1番を切ると手前の半分が出て、入れると奥の半分が出る。
#   手前の半分から跳び、宙に浮いた1番のボタンへ触れると奥の半分に降りられる。天井が低いので、傾けずに跳んでも渡れない。
#   渡りそこねても、仕切りの面を登って縁へ戻れる。
#   3-13 は向こう岸にある。
# - ジグザグの縦穴（3-14〜3-16）: 左の壁に4マスのひさしが3段ある。
#   右の壁の段へ跳び、そこから左上へ跳んでひさしを越える。
#   1段目の右の段は1番を切ると出る。3段目の右の段は0番を切ると出る。2段目の右の段はいつもある。
#   段とひさしの間は段ごとに変えた。
#   3-14 は1段目のひさしの上、3-15 は2段目の右の段、3-16 は縦穴の上の床にある。
# - 門と塔（3-17）: 縦穴の上から右へ進むと門がある。門は0番を入れると閉じる。
#   門の手前の0番を押すと、門が閉じる。門を抜けてから奥の0番を押すと、塔のふたが開く。
#   3-17 は塔の右の段にある。段の上のひさしを越えると尾根に出る。
# - 頂の尾根（3-18・3-19）: 尾根は西へ4マスずつ2段上がる。段の上の端には張り出しがあり、床から跳ばないと越えられない。
#   3-18 は下の段、3-19 は中の段にある。いちばん上の段に N があり、関所（=）が囲む。
#
# R を押すと重力が戻る。どの扉からも落ちていけば下の床へ戻れる。
# 段は4マス以上にして、傾けずに跳んでも次の扉へ届かないようにした。
# 道から 2.5 マスより遠い空きは岩で埋める（fill）。
# 扉の番号は低い順に付き、同じ高さでは左から付く。
# 部屋で R を押すかやられると、仕掛けは初めに戻る。面から戻ると、入る前の仕掛けの状態のままその面の扉の前に立つ（HubMemory.cs）。
import io, os, sys, math
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

W, H = 64, 115
g = [['#'] * W for _ in range(H)]


def rect(x0, y0, x1, y1, ch='#'):
    """(x0,y0)〜(x1,y1) を ch で埋める。y は上向き"""
    for x in range(min(x0, x1), max(x0, x1) + 1):
        for y in range(min(y0, y1), max(y0, y1) + 1):
            g[H - 1 - y][x] = ch


def air(x0, y0, x1, y1):
    rect(x0, y0, x1, y1, ' ')


def put(x, y, c):
    g[H - 1 - y][x] = c


# 草地（左下）
air(1, 1, 10, 7)
put(1, 1, 'P'); put(3, 1, 'S')
rect(5, 1, 6, 1); put(5, 2, 'D')                         # 3-1 低い小山
rect(8, 1, 9, 2); put(8, 3, 'D')                         # 3-2 高い段
# 洞窟と穴
air(11, 5, 30, 10)
air(11, 1, 14, 2)
air(15, 1, 22, 4)                                        # 穴
rect(15, 4, 22, 4, 'k')                                  # 0番で架かる橋
put(13, 7, '0')
put(18, 3, '1')                                          # 穴の底の1番
rect(24, 5, 25, 6); put(24, 7, 'D')                      # 3-3 橋の先の岩
rect(27, 5, 27, 10, 'b')                                 # 1番で消える柱
rect(29, 5, 30, 8); put(29, 9, 'D')                      # 3-4 柱の奥
put(28, 7, '0')
put(28, 10, '1')                                         # 柱の奥から出る1番
# 上の棚と縦穴
air(14, 12, 30, 13)
air(21, 14, 30, 14)
rect(28, 11, 30, 11, 'k'); rect(28, 12, 30, 12, 'b')     # 3-4 の上の天井
put(16, 12, 'D')                                         # 3-5
put(14, 12, '<')                                         # 棚の左の角の左スイッチ
air(14, 13, 14, 16)                                      # 細い縦穴
# 広間と煙突
air(14, 17, 23, 28)
air(14, 23, 15, 32)                                      # 煙突
rect(14, 21, 15, 22)                                     # 左の壁から張り出した岩
put(18, 17, 'D')                                         # 3-6 広間の床
put(15, 23, 'D')                                         # 3-7 張り出した岩の上
rect(16, 24, 17, 24, 'k'); put(16, 25, 'D')              # 3-8 0番で現れる岩
put(19, 21, '0')
rect(14, 30, 15, 30, 'k'); put(19, 27, '0')              # 煙突のふた
# 3-9 の岩棚
air(16, 31, 34, 32)
put(17, 31, 'D')                                         # 3-9
# 背の高い部屋（3-10・3-11）。左の壁を登る。ふたは0番で消える
LIP = 56                                                 # 上の通路の床の高さ
air(16, 33, 24, LIP)
rect(20, 36, 22, 36); put(21, 37, 'D'); put(22, 40, '0')   # 3-10 浮いた岩と0番
rect(16, 42, 19, 42, 'a')                                # 壁のふた（4マス）
rect(19, 47, 24, 47); put(22, 48, 'D')                   # 3-11 仕切りに付いた棚
# 割れ目。仕切りの右は下の岩棚まで落ちる
rect(25, 33, 26, LIP)                                    # 仕切り
air(27, 33, 35, LIP)
rect(27, 39, 30, 39)                                     # 仕切りの面のひさし。下から登らせない
# 低いトンネルの橋（3-12・3-13）。b と l の半分ずつで、宙の1番のボタンへ触れて渡る
air(16, LIP + 1, 26, LIP + 5)
air(27, LIP + 1, 36, LIP + 3)                            # 天井が低く、傾けないと渡れない
rect(19, LIP, 26, LIP); put(22, LIP + 1, 'D')            # 3-12 登りきった縁
rect(27, LIP, 29, LIP, 'b'); rect(32, LIP, 35, LIP, 'l')
put(31, LIP + 2, '1'); put(23, LIP + 4, '1')
# ジグザグの縦穴（3-14〜3-16）。左のひさしは右の段から回り込む
TOP = 84                                                 # 縦穴の上の床の高さ
air(37, LIP + 1, 42, TOP + 4)
put(40, LIP + 1, 'D'); put(41, 59, '1')                  # 3-13 向こう岸
rect(37, 64, 40, 64); rect(39, 61, 42, 61, 'b')          # 1段目。右の段は1番を切ると出る
put(38, 65, 'D')                                         # 3-14 ひさしの上
rect(37, 73, 40, 73); rect(39, 69, 42, 69)               # 2段目
put(41, 70, 'D')                                         # 3-15 右の段
rect(37, 80, 40, 80); rect(39, 78, 42, 78, 'a')          # 3段目。右の段は0番を切ると出る
put(39, 75, '0')
rect(39, TOP, 47, TOP); put(41, TOP + 1, 'D')            # 3-16 縦穴の上
# 門と塔（3-17）。門の手前の0番は門を閉じる。門を抜けてから奥の0番で塔のふたを開ける
air(43, TOP + 1, 54, TOP + 4)
rect(47, TOP + 1, 47, TOP + 4, 'k')                      # 門
put(45, TOP + 3, '0'); put(51, TOP + 3, '0')
air(55, TOP + 1, 60, TOP + 17)
rect(55, TOP + 8, 58, TOP + 8, 'a')                      # 塔のふた
rect(57, TOP + 11, 60, TOP + 11); put(59, TOP + 12, 'D')   # 3-17 塔の右の段
rect(55, TOP + 15, 58, TOP + 15)                         # 塔の上のひさし
# 頂の尾根（3-18・3-19・N）。西へ4マスずつ2段上がる。段の上の端に2マスのひさし
R0 = TOP + 17
air(44, R0, 54, R0 + 5); put(50, R0, 'D')                # 3-18
air(30, R0 + 4, 45, R0 + 8); rect(44, R0 + 3, 45, R0 + 3)
put(38, R0 + 4, 'D')                                     # 3-19
air(16, R0 + 8, 31, R0 + 11); rect(30, R0 + 7, 31, R0 + 7)
put(20, R0 + 8, 'N'); put(19, R0 + 8, '='); put(21, R0 + 8, '='); rect(19, R0 + 9, 21, R0 + 9, '=')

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


RAW = '\n'.join(''.join(r) for r in g)
if __name__ == '__main__' and sys.argv[1:2] == ['--raw']:
    print(RAW); sys.exit()
HUB = fill(RAW)
rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
# 2026-12-26 に点の低い面を外したので、残す扉だけにする。上の番号は外す前のもの。部屋の形は変えていない
KEEP = [1, 3, 7, 10, 12, 13, 14, 16, 19]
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
# 順に進むと 3-5 までは何も入れず、3-6 から上は左スイッチが入っている
ok &= hub_doors.remembered(opened, route=[r for i, r in enumerate([''] * 5 + ['<'] * 14, 1) if i in KEEP])
print()
# 3-1・3-2 は何も要らない。3-3 は橋の0番、3-4・3-5 は0番と1番が要る。3-6 から上は左スイッチも要る
expected = [set()] * 2 + [{'0'}] + [{'0', '1'}] * 2 + [{'0', '1', '<'}] * 14
expected = [e for i, e in enumerate(expected, 1) if i in KEEP]
assert HUB.count('D') == len(expected), (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)
print()
print('ALL OK' if ok else 'SOMETHING FAILED')
