# 星の下書き: 4-22 帰りを止める一方通行の箱道（実機で星が取れなかったのを直す）
# 動かし方（プロジェクトのフォルダで）: PYTHONIOENCODING=utf-8 python tools/stage_check/drafts/w4t_4-22.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w4kit import *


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


# ---------------------------------------------------------------- 4-22 帰りを止める一方通行の箱道
# Neon の n4-05。扉の無い候補の面（2026-12-08）。
# 形: 一画面（20x16）。上に一方通行の柱と1マスの縦穴がある箱道、下に0の扉と左上の星の小部屋を備えた二重の通路。
# 気づく: 一方通行の柱 ] は右へ滑る箱を通して0を踏ませるが、左へ引き戻した箱を1マスの穴の真上で止めて1へ落とす。
# 選ぶ: 右スイッチで0を押させたあと右スイッチを切ってから開いた扉の左スイッチを踏み、1が押されたら左スイッチも切って右のトゲを越す。
# やる: 右スイッチを入れ切りして箱に0を踏ませて扉を開き、段を登って扉の奥の左スイッチを入れ切りし箱を ] で止めて1へ落とす。下へ戻って右スイッチを入れ、底の3連トゲを右へ大きく跳び越えて右下の扉へ入る。
# 素直な手: 右スイッチを入れたまま左スイッチを踏むと重力が打ち消し合って箱が戻らず、左スイッチを入れたまま右のトゲを跳ぶと左傾きに引かれて落ちる。
# 星: (1, 6)。下の通路の左上の小部屋。小部屋の底 (x 1〜2, y 4) と右の壁 (x 3, y 5〜6) は扉 b と同じ切り替え壁。柱で止めた箱が 1 に落ちると開く。
#   真上へ跳んでも届かない高さにあり、左へ傾いたまま左の壁を歩いて上がらないと入れない。
#   左スイッチで箱を 1 へ落としたら、左スイッチを入れたまま部屋を出る。段の左のはしから歩いて下りる。
#   左下へ斜めに落ちて床のトゲ (3, 1) の上を越え、左の壁に着く。壁を上がって取る。
#   帰りは左へ傾いたまま、壁から右へ跳んで床のトゲ (3, 1) を越える。傾きと逆へ跳ぶので低くて短く、ゴール前の3連トゲで習う「傾いたまま右へ跳ぶと届かない」をぎりぎりで越えさせる。
#   柱か < が無いと箱は 1 に落ちず、口も開かない（下の star_needs）。
# 2026-12-12 に星を置き直した。前の星 (17, 10) は、口が開いたら右上の小部屋へ跳び込むだけで取れた（危ない所が増えない）。
#   右上の小部屋と、その手前の天井の空き (x 8〜14, y 10) を埋めた。S の左のトゲを2つから1つ (3, 1) にした。2つだと壁から跳んで越せない。
# 2026-12-12 に実機で星が取れず直した。直す前は小部屋の右の壁 (3, 5〜6) の面に降りて、その下の角から落ちていた。
#   実機は角から真下へ落ちて、床のトゲ (3, 1) に当たった。この壁を b にして、口と同時に開く形にした。
#   段から落ちる線はこの壁に当たらず、トゲの上を越えて左の壁に着く。星の場所は変えていない。
MAP = '''
####################
# B   ]           0#
####### ############
#     #1#          #
####################
#      #############
#      a       #####
#  <   a       #####
########           #
#* b       X    X  #
#  b   ###         #
#bb                #
#         >      ###
#       ###      b #
#  X  S      XXX bG#
####################'''

t = stage('4-22', MAP, '> 0 > < 1 < >', dead_ok=True)
replaced('4-22', t, {
    'no box': [(2, 14, ' ')],
    'no one-way ]': [(6, 14, ' ')],
})
star_needs('4-22', t, {'no one-way ]': [(6, 14, ' ')], 'no <': [(3, 8, ' ')]})
star_sure('4-22', t)

finish()
