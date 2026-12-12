# 星の下書き: 5-31 1つのボタンで低い戸と高い戸が入れ替わるので、押す溝を選ぶ（遊ぶ順では 5-10。実機で星が取れなかったのを直す）
# 動かし方（プロジェクトのフォルダで）: PYTHONIOENCODING=utf-8 python tools/stage_check/drafts/w5t_5-31.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w5kit import *
import heapq, stagekit
import stage as sim


def star_sure(name, text, goal_depth=0.8):
    """星を取ってからゴールする手順を star_sure.py と同じ見方で探す。探すのは world3.py の sure_plan。
    スイッチとボタンの当たりを ±0.1 変えた3つの世界で、同じになる手順を探す。トゲは0.15マス大きくする。
    ゴールは goal_depth より深く重なったときに着いたと見る。
    見つけた手順に、実機でずれやすい手（plan_faults）が無いことも見る"""
    import io
    sc = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    src = io.open(os.path.join(sc, 'world3.py'), encoding='utf-8').read()
    ns = dict(search=search, sim=sim, stagekit=stagekit, World=World, P=P, heapq=heapq)
    exec(src[src.index('SW0, BTN0 ='):src.index('def run_at(')].replace('def stage(', 'def _unused_stage('), ns)
    rows = text.split(chr(10))
    stars = frozenset((x, len(rows) - 1 - r) for r, l in enumerate(rows) for x, c in enumerate(l) if c == '*')
    base_step, base_key = sim.P.step, search.key

    def step(s):
        base_step(s)
        got = getattr(s, 'got', frozenset())
        now = frozenset(c for c in stars if c not in got and stagekit.star_hit(s.pos, c, 0.25))
        if now:
            s.got = got | now
        if s.won and not (abs(s.pos[0] - s.w.goal[0]) < goal_depth and abs(s.pos[1] - s.w.goal[1]) < goal_depth):
            s.won = False
        if s.won and getattr(s, 'got', frozenset()) != stars:
            s.won, s.dead = False, True
    sim.P.step = step
    search.key = lambda p: base_key(p) + (getattr(p, 'got', frozenset()),)
    try:
        plan = ns['sure_plan'](text, limit=200000)
    finally:
        sim.P.step, search.key = base_step, base_key
    bad = plan_faults(text, plan) if plan else []
    ok = bool(plan) and not bad
    print('    %-58s %s  %s' % (name + ': star route, same in 3 worlds', ('; '.join(bad) or search.summarize(plan)) if plan else 'none', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def plan_faults(text, plan):
    """手順の中から、実機でずれやすい手を探す。
    - 重力があるときに壁の面のはしから歩いて落ちる手で、真下に落ちるとトゲ（0.15マス太らせる）に当たる所。
      2026-12-12 の 4-22 では、計算は傾きで左へ流れてトゲを越えた。実機は面のはしから真下へ落ちてトゲに当たった。
    - 宙で重力スイッチに触れる手のうち、触れなかったらやられる所（触れて弧を変えることが要る所）。
    - 面のはしから0.2マス以内に着く手。実機は着く所が少しずれて、はしを外れる（2026-12-12 の 5-31 の石）。"""
    bad = []
    p = search.settle(P(World(text)))
    for i, act in enumerate(plan):
        q = search.apply(p, act)
        new = q.log      # search.apply は1手ごとに log を空にする
        for e in new:
            if e[0] == 'land' and near_edge(q, e[3], e[2]):
                bad.append('move %d lands within 0.2 of an edge' % (i + 1))
            if e[0] == 'walkoff' and p.n[1] < 0.5 and p.gravity() != (0.0, 0.0) and straight_drop_hits(q, e[2]):
                bad.append('move %d walks off a wall face over a spike' % (i + 1))
        air = False
        for e in new:
            if e[0] in ('jump', 'walkoff', 'lost'):
                air = True
            elif e[0] == 'land':
                air = False
            elif e[0] == 'switch' and air:
                sw = sim.SW_BOX_HALF
                sim.SW_BOX_HALF = 0.01
                try:
                    r = search.apply(p, act)
                finally:
                    sim.SW_BOX_HALF = sw
                if r is None:
                    bad.append('move %d needs a switch touch in the air' % (i + 1))
        p = q
    return bad


def near_edge(p, pos, n, d=0.2):
    """pos に面 n で着いたとき、面に沿って d だけずれると支えが無くなるか。壁に当たる向きは見ない"""
    t = (n[1], -n[0])
    for sg in (1, -1):
        step = (t[0] * sg, t[1] * sg)
        if p.cast(pos, step, d) is None and not p.sup((pos[0] + step[0] * d, pos[1] + step[1] * d), n):
            return True
    return False


def straight_drop_hits(p, pos):
    """pos から真下へ落ちたとき、床より先にトゲ（半分 0.45）に当たるか。実機は左右に0.2マスほどずれたので、0.3マス広く見る"""
    x, y = pos
    tops = [c[1] + 0.5 for c in p.w.solid if abs(c[0] - x) < 0.9 and c[1] < y]
    tops += [r[1] + r[2] for r in p.wall_rects() if abs(r[0] - x) < 0.4 + r[2] and r[1] < y]
    floor = max(tops) if tops else -99.0
    return any(abs(c[0] - x) < 0.85 + 0.3 and c[1] < y and c[1] + 0.45 > floor for c in p.w.spikes)


# ---------------------------------------------------------------- 5-31 1つのボタンで低い戸と高い戸が入れ替わるので、押す溝を選ぶ（10番め。ファイル 5-16 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「トゲの仕切りの口を、下と上で回り分ける」。
#   批評は「一本道」「上スイッチ1つのあと、見えている低い口と高い口を順にくぐるだけ」「広いだけ」。
#   一画面にした。2つの口を、同じボタン0で逆に開け閉めする戸にした（低い戸 a は初め閉じ、高い戸 k は初め開いている）。
# 形: 一画面（20x13）。トゲの仕切りが2本あり、左から左の溝・まん中の溝・右の溝。
#     左の仕切りの下に低い戸 a、右の仕切りの上に天井まで届く高い戸 k。S はまん中の溝の床。上スイッチは左の溝の床のすみ。
#     0 は2つ。まん中の溝の床の台（高さ2）の右はし（13, 3）と、左の溝の天井（4, 11）。G は右の溝の床。
#     左の溝には、0 を偶数回押したときだけ出る宙の石（a、5, 7）と、トゲで上下をはさんだ奥行き2マスのくぼみ（星）がある。
# 気づく: 高い戸は初めから開いているが、重力があると届かない。浮くための上スイッチは、閉じた低い戸の向こう。
#         0 を押すと低い戸が開くが、高い戸が閉じる。浮いたら天井を歩いて高い戸を抜けられる。
# 選ぶ: 0 をどの溝で押すか。左の溝の0を押すと、低い戸が閉まって左の溝に閉じこめられる。
# やる: 重力のまま台に跳び乗って0を踏み、開いた低い戸をくぐって上スイッチで浮く。まん中の溝へ戻り、
#       天井から台の上へ下りて0を踏み直す。高い戸が開いたら天井へ跳び、天井を歩いて高い戸を抜け、G の上から下りる。
# 素直な手: 開いている高い戸へ重力のまま向かう。届かず、0 を踏むと閉じてしまう。
#           浮いたあと、近くの左の溝の0を押す。高い戸は開くが、低い戸が閉まって左の溝から出られない。
#           浮いたまま床を歩いて台へ戻ると、台の角で天井へ放り出される。台の0は上から下りないと踏めない。
# トゲ: 2本の仕切り（戸のところだけ空く）。右の溝の右の壁の下（壁を歩いて G へ下りられないように）。星のくぼみの上下。
# 星: 左の溝の左の壁のくぼみ（1, 8）。くぼみは2段（y 7〜8）で、真横に飛ばないと入れない。
#     その線を出すのは、0 を偶数回押したときだけ出る宙の石だけ。左の溝の0（おとり）を押して閉じこめられ、
#     石の上から左へ歩いて出て取る。もう一度0を押して低い戸を開けて出る。ゴールよりボタンが2回多い。
#     帰りはくぼみから石の左の面へ跳ぶ。低く跳ぶと、くぼみの下のトゲに当たる。
#     石の面を上へ歩いて出ると、天井へ放り出されて真上の0を押す。石が消えて低い戸が開くので、床へ下りて出る。
# 2026-12-12 に実機で星が取れず直した。くぼみは1段で、石の上から飛ぶ線とトゲの間が0.05マスしかなかった。
#   帰りは石の左の面のはし（0.17マスだけ重なる所）に着き、天井から仕切りのそばへ斜めに長く飛んでいた。実機はこの跳びで仕切りのトゲに当たった。
#   くぼみの下のトゲを1段下げて、くぼみを2段にした。石を (4, 7) から (5, 7) へ動かした。おとりの0は (3, 11) から (4, 11) へ動かした。
#   0は石の左の面の真上にあり、面から放り出されると必ず押す。天井から真下へ下りて石に乗る。


def two_doors(decoy=True, stone=True, star=True):
    g = Grid(20, 13)
    g.fill(6, 6, 1, 11, 'X'); g.put(6, 1, 'a'); g.put(6, 2, 'a')       # 左の仕切りと低い戸（初め閉じている）
    g.fill(15, 15, 1, 8, 'X'); g.fill(15, 15, 9, 11, 'k')              # 右の仕切りと高い戸（初め開いている）。戸は天井まで
    g.put(1, 1, '^')
    if decoy:
        g.put(4, 11, '0')                 # 左の溝の0（おとり）。押すと低い戸が閉まる。石の左の面の真上
    if stone:
        g.put(5, 7, 'a')                  # 0 で閉じたときだけ出る石。星のためだけに使う
    g.put(1, 9, 'XX'); g.put(1, 6, 'XX')  # 星のくぼみの上下（くぼみは2段）
    if star:
        g.put(1, 8, '*')
    g.fill(11, 13, 1, 2); g.put(13, 3, '0')   # まん中の溝の台と、その右はしの0。重力なら跳び乗れる。無重力では上から下りないと台に立てない
    g.put(9, 1, 'S')
    g.put(17, 1, 'G')
    g.face(18, [2, 3, 4, 5, 6])           # 右の溝の右の壁の下
    return g


def stage_b(name, text, expected, decoys):
    """world5.py の stage と同じ確かめ方。ただし置いたものを外す調べは場所ごとに行い、decoys の場所はおとり（外しても解ける）と見る"""
    MAPS[name] = text = write(out, name, text)
    check(name, text, dead_ok=False, margin=True)
    order(name, text, expected)
    rows = text.split('\n')
    H = len(rows)
    notes, ok = [], True
    for (x, y, c, sol) in search.drop_each(text.replace('*', ' ')):
        if (x, y) in decoys:
            good = sol is not None
            notes.append('%s(%d,%d) decoy' % (c, x, y) if good else '%s(%d,%d) NG (decoy but needed)' % (c, x, y))
        else:
            good = sol is None
            notes.append('%s(%d,%d) needed' % (c, x, y) if good else '%s(%d,%d) NG (solvable without it)' % (c, x, y))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)
    clearance(name, text)
    return text


M = stage_b('5-31', two_doors().text(), '0 ^ 0', decoys={(4, 11)})
star_needs('5-31', M, {'no stone': [(5, 7, ' ')], 'no left button': [(4, 11, ' ')]})


def door_rules(name, text):
    """高い戸を抜けて右の溝に入る手は、どれも浮いているとき。左の溝で低い戸が閉じているあいだ（0 が偶数回）は、
    左の溝から出る手が無い（左の溝の0を押すと閉じこめられる）"""
    gravity_in, escape = [], []
    for (p, a, q) in search.explore(text):
        if q is None:
            continue
        if p.pos[0] < 14.5 and q.pos[0] > 15.5 and tuple(q.sec) != (0.0, 1.0):
            gravity_in.append((round(p.pos[0], 2), round(p.pos[1], 2), a))
        if p.pos[0] < 5.6 and not p.tog.get(0, False) and q.pos[0] > 6.4:
            escape.append((round(p.pos[0], 2), round(p.pos[1], 2), a))
    ok = not gravity_in and not escape
    print('    %-58s %s  %s' % (name + ': high door only afloat, left groove sealed by 0',
                                 'gravity in %s, escapes %s' % (gravity_in[:2], escape[:2]) if not ok else 'ok', 'ok' if ok else 'NG'))
    results.append(ok)


door_rules('5-31', M.replace('*', ' '))
star_sure('5-31', M)

finish()
