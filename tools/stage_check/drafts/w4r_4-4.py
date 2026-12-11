# ---------------------------------------------------------------- d4-4 箱を柱の左へ通してから、右に傾ける（5番め。ファイル 4-4 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「柱は箱を止めるが、自分は通り抜けられる」。
#   レビューで「一本道でスイッチは1つ。柱を抜ける前に切るだけ」と言われた。
#   使うのは < と > と柱の向こうの < 。右の傾きを、トゲの天井の下をくぐる低い跳びと箱を柱へ寄せることの両方に使う。
# 形: 一画面（20x8）。右に S の床と、宙の < と >。床の下は箱だけが通る低い通路で、箱は S の下にある。
#     まん中は床の穴で、上はトゲの天井。穴の底のトゲは箱だけが抜ける。その左に一方通行の柱（[）。柱の上はトゲ。
#     左は箱の止まる所と星の部屋。G は部屋の屋根の上の天井のくぼみにある。屋根の横に < がある。
# 気づく: 箱は柱の右にある。> で右に傾くと箱は右の端へ流れ、柱には着かない。< なら柱を左へすり抜けて、左の壁まで行く。
#         穴の上はトゲの天井で、ふつうの跳びは当たる。右に傾けた低い跳びなら、くぐって越えられる。抜けると戻れない。
# 選ぶ: 穴を越すための > を、いつ入れるか。先に < で箱を柱の左へ通してから > にすると、同じ傾きで箱が柱に止まる。
# やる: < を入れて箱を左の壁まで送る。> を入れて < を切り、箱が柱に止まるのを見る。
#       右に傾いたまま低く跳んで穴を越し、柱を抜ける。屋根の横の < で傾きを打ち消し、箱から屋根へ跳んで G に触れる。
# 素直な手: 穴を越すために、目の前の > をすぐ入れる。箱は右の端へ流れ、端のボタンを踏んで左の扉が開く。
#           開いた扉に気を取られて穴を越すと、柱の左に箱が無い。屋根に届かず、戻れない（R でやり直す）。
#           > と < を両方入れたままだと重力はまっすぐで、跳ぶとトゲの天井に当たる。
# トゲ: 穴の上の天井（5マス）と穴の底（2マス）、柱の上（3マス）。
#   右に傾いたまま柱の左の面を登り、屋根へ跳ぶ抜け道を柱の上のトゲがふさぐ。壁にすると登れてしまう。
# 星: 左の扉の奥（x=1, y=2）。箱が右の端のボタン 0 を踏むと扉が開く。
#     素直な手の「先に > を入れる」をしてから、< で箱を呼び戻し、> でもう一度柱へ寄せる。
#     ゴールより切り替えが3回多い（> を入れて切る、箱のボタン）。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w4kit import *


def canvas(W, H):
    """外枠を含めた座標で組む。左の外枠が x=0、下の外枠が y=0"""
    cv = stagekit.Canvas(W - 2, H - 2)

    def put(x, y, ch):
        cv.put(H - 2 - y, x - 1, ch)

    def fill(x0, x1, y0, y1, ch='#'):
        for y in range(y0, y1 + 1):
            cv.span(H - 2 - y, x0 - 1, x1 - 1, ch)
    return cv, put, fill


cv, put, fill = canvas(20, 8)
fill(10, 10, 2, 2)                   # 穴の左の床（越した所）
fill(13, 18, 2, 2)                   # S の床。下は箱の通路（y=1）
fill(11, 12, 1, 1, 'X')              # 穴の底のトゲ。箱は抜ける
fill(9, 13, 5, 5, 'X')               # 穴の上のトゲの天井。ふつうの跳びは当たる
fill(8, 18, 6, 6)                    # 天井
fill(1, 7, 6, 6)                     # 左の天井
put(8, 1, '['); put(8, 2, '[')       # 一方通行の柱。箱は右へ来ると止まり、自分は左へ抜ける
fill(8, 8, 3, 5, 'X')                # 柱の上のトゲ
fill(1, 2, 4, 4)                     # 星の部屋の屋根。G の台になる（立つのは y=5）
put(2, 6, 'G')                       # 屋根の上の天井のくぼみ。屋根に乗って跳ぶと触れる
put(16, 1, 'B')                      # 箱は S の下の通路
put(18, 1, '0')                      # 通路の右の端。箱だけが踏む
fill(2, 2, 1, 3, 'a')                # 星の扉
put(1, 2, '*')
put(15, 5, '<'); put(18, 5, '>')     # 宙のスイッチ。歩くだけでは触れない
put(3, 3, '<')                       # 屋根の横。> を打ち消す
put(17, 3, 'S')
t = stage('d4-4', cv.text(), '< > < <', obstacles='0', dead_ok=True)
star_needs('d4-4', t, {'no 0': [(18, 1, ' ')], 'no box': [(16, 1, ' ')]})


def never_wins(name, text, label, pred, must_happen=True):
    """pred(状態) が真になった状態からは、どう動いてもゴールできないこと。must_happen なら、その状態に届くことも見る"""
    moves = search.explore(text)
    back, wins, hit = {}, set(), set()
    for (p, a, q) in moves:
        pk = search.key(p)
        if q.won:
            wins.add(pk)
            continue
        qk = search.key(q)
        back.setdefault(qk, set()).add(pk)
        if pred(q):
            hit.add(qk)
    good, stack = set(wins), list(wins)
    while stack:
        k = stack.pop()
        for prev in back.get(k, ()):
            if prev not in good:
                good.add(prev)
                stack.append(prev)
    bad = hit & good
    ok = not bad and (bool(hit) or not must_happen)
    print('    %-58s %s  %s' % (name + ': ' + label, '%d states, %d can still win' % (len(hit), len(bad)), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def straight_crossing_without_edge(name, text):
    """穴の左のふち（x=10, y=2）は、落ちると助からないようにするための床。外すと、まっすぐな重力で歩いて落ちても
    穴の左の通路に下りられる（穴を越すのに傾きが要らなくなる）。足場ではないので each_needed には入れない"""
    rows = [list(r) for r in text.split(chr(10))]
    H = len(rows)
    rows[H - 1 - 2][10] = ' '
    t2 = chr(10).join(''.join(r) for r in rows)
    found = any(p.pos[0] > 12.4 and q.pos[0] < 10.6 and not q.dead and tuple(p.sec) == (0.0, 0.0) for (p, a, q) in search.explore(t2))
    print('    %-58s %s  %s' % (name + ': without the far edge', 'crossed straight' if found else 'not crossed straight', 'ok' if found else 'NG'))
    stagekit.results.append(found)


never_wins('d4-4', t, 'crossed with the box right of the pillar', lambda q: q.pos[0] < 8 and any(b[0] > 8 for b in q.boxes))
never_wins('d4-4', t, 'left of the pillar while tilted left', lambda q: q.pos[0] < 8 and q.sec[0] < 0, must_happen=False)
straight_crossing_without_edge('d4-4', t)
finish()
