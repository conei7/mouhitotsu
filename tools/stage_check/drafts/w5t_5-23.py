# 星の下書き: 5-23 抜けた裏面に立つ一方通行の輪（遊ぶ順では 5-21。実機で星が取れなかったのを直す）
# 動かし方（プロジェクトのフォルダで）: PYTHONIOENCODING=utf-8 python tools/stage_check/drafts/w5t_5-23.py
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


# ---------------------------------------------------------------- 5-23 抜けた裏面に立つ一方通行の輪
# Neon の n5-04。扉の無い候補の面（2026-12-08）。
# 2026-12-09 に直した。前は解く手順の半分近く（near 0.48）がトゲから1.5マス以内で、使わない広間も残っていた。
#   右の広間と右上を埋めて 23x17 を 20x17 にし、S の部屋の上と、下の右の部屋の上半分も埋めた。
#   左上の部屋の床のトゲを1段下げて、通路から飛ぶ線から離した。0を押して跳ぶ線の上のトゲは壁にした。
#   星は前の中段左の横穴（板を使わずに取れた）から、[ の裏のてっぺんへ移した。
# 形: 広い面（20x17）。下の段に一方通行の縦板 ]、上の段に [ を置いた輪。右の縦穴で上の段へ上がる。
# 気づく: 縦板は片方からだけ抜けられる。抜けた先の壁から跳び戻ると、板の裏に立てる。
# 選ぶ: ] を抜けて右の壁に着いたあと、壁を上がるか、] の裏へ跳び戻るか。上の段では、通路をどの高さで飛ぶか。
# やる: 上スイッチで浮き、天井のはしから歩いて出て下の隙間を抜け、] を突き抜けて右の壁に着く。] の裏へ跳び戻って上がり、
#   てっぺんから真横に跳んで0を押す。右の縦穴を上がり、通路の床の高さで左へ飛ぶ。[ を抜けて左の壁に着き、
#   [ の裏へ跳び戻って、左上のゴールへ跳ぶ。
# 素直な手: 右の壁に着いたまま上へ歩くと、壁のトゲ。通路の天井の高さで飛ぶと、[ の奥のトゲか左の壁のトゲ。
#   左の壁に着いたまま上へ歩くと、壁のトゲ。
# 星: [ の下をくぐった奥のすみ (8, 9)。左上の部屋の床のトゲをもう1段下げ、[ の下に体1つぶんのすき間を作った。
#   [ を抜けて左の壁に着いたあと、Shift で右下へ跳ぶと、[ の下をくぐって奥の壁のすみに着く。
#   左の壁を床のトゲのそばまで下りて、真横に跳んでもよい。低すぎると床のトゲ、高すぎると [ の裏に着いて届かない。
#   帰りは真横に跳んで左の壁へ戻り、[ の裏へ跳んでゴールへ。
#   ゴールは [ を抜けてから裏に立つ。星は同じ [ の下をくぐる線を選ぶ。[ が無いと上の段に戻れず、取ってもゴールできない。
# 2026-12-12 に星を置き直した。前の星 (6, 14) は [ の裏のてっぺんで、裏に立ったあと0.2秒歩き上がるだけで取れた。危なくもなかった。
#   2026-12-09 に試したゴールの真下 (1, 13) は、トゲを太らせると取れなかった。今の所はトゲを0.45マスに太らせても取れる。
# 2026-12-12 に実機で星が取れず直した。つまずいたのは星ではなく、初めの上スイッチの所だった。
#   上スイッチを踏んだあと、浮いたまま歩き過ぎて床のトゲ (9, 1) に当たった。
#   ゴールだけの手順も、当たりを ±0.1 変えると同じにならなかった（star_sure.py の見方で手順が無い）。
#   上スイッチを (8, 1) から (7, 1) へ動かし、空いた (8, 1) を壁にした。天井の塊 (8, 3) を左へ広げて (7〜8, 3) にした。
#   上スイッチを踏んで右へ歩き続けると、壁 (8, 1) の面を上がって塊の下へ放り出される。そのまま塊の下に立つ。
#   塊の下から右へ歩いて出て、トゲ (9, 1) と (9, 3) の間の隙間を抜けるのは前と同じ。星の場所と取り方は変えていない。
MAP = '''
####################
#XXXXXXXX###########
#G     [X###########
#      [X###########
#X     [  a        #
#      [  a        #
#        ########  #
#       *#X#####   #
#XXXXXXXXX]    0   #
#########X] ########
#########X] ########
#########X] XXXX####
#########X]    X####
#      ##X]     ####
#         ]     ####
# S XX ^#X]XXXXX####
####################'''

M = stage('5-23', MAP, '^ 0', wide=True)
replaced('5-23', M, {
    'no ]': [(10, y, ' ') for y in range(1, 9)],
    'no [': [(7, y, ' ') for y in range(11, 15)],
})
star_needs('5-23', M, {'no [': [(7, y, ' ') for y in range(11, 15)]})
star_edge('5-23', M)
star_sure('5-23', M)

finish()
