# 星を取ってからゴールする手順を、実機でずれにくい形で探す確かめ（world4.py と world5.py が使う）。
# star_sure は tools/stage_check/star_sure.py と同じ見方。plan_faults は実機でずれやすい手を探す。
# 2026-12-12 に、4-22・5-23・5-31 の星が実機で取れなかったのを直したときに足した。
import io, os, sys, heapq
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, stagekit
import stage as sim
from stage import World, P


def star_sure(name, text, goal_depth=0.8):
    """星を取ってからゴールする手順を star_sure.py と同じ見方で探す。探すのは world3.py の sure_plan。
    スイッチとボタンの当たりを ±0.1 変えた3つの世界で、同じになる手順を探す。トゲは0.15マス大きくする。
    ゴールは goal_depth より深く重なったときに着いたと見る。
    見つけた手順に、実機でずれやすい手（plan_faults）が無いことも見る"""
    sc = os.path.dirname(os.path.abspath(__file__))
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
