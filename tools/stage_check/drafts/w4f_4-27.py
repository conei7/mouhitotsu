import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w4kit import *
import heapq
from stage import World, P
from star_check import star_extra

# ---------------------------------------------------------------- 当たりを ±0.1 変えても同じになる手順（world3.py の sure を写した）
# 跳びながら宙のスイッチに触れて弧を変える手は、実機では触れる時が1〜2コマずれて行き先が変わる。
# スイッチとボタンの当たりを 0・+0.1・-0.1 にした3つの世界で同じ手を打ち、触れる順と着く所（0.3マス以内）が
# 3つとも同じになる手順があることを見る。トゲは0.15マス大きくして探す。
SW0, BTN0 = sim.SW_BOX_HALF, sim.BTN_HALF
NEAR = 0.1
CLOSE = 0.3
PLANS = {}


def touched(q):
    return tuple((e[0], e[2], e[3]) for e in q.log if e[0] in ('switch', 'button'))


def apply_at(p, act, d):
    """スイッチとボタンの当たりを d マス変えて1手打つ"""
    sim.SW_BOX_HALF, sim.BTN_HALF = SW0 + d, BTN0 + d
    try:
        return search.apply(p, act)
    finally:
        sim.SW_BOX_HALF, sim.BTN_HALF = SW0, BTN0


def sure_plan(text, jump_cost=30, limit=60000):
    """3つの世界で同じ手を同時に打ち、どの手でも触れるものと着く所が3つとも同じになる手順を探す。
    数え方は search.plain と同じ（歩き1、跳び30、ふちに降りる跳びは+200）"""
    sim.SPIKE_HALF = 0.45
    try:
        trio = tuple(search.settle(P(World(text))) for _ in range(3))
        if trio[0] is None:
            return None
        sk = search.key(trio[0])
        best = {sk: 0}
        came = {sk: (None, None)}
        heap = [(0, 0, trio)]
        tick = 0
        while heap and len(best) < limit:
            cost, _, trio = heapq.heappop(heap)
            # ゴールした状態は先に見る。world3.py の版は先に best と比べていた。G に触れた所（y=5.1）と屋根に立つ所（y=4.9）は
            # search.key で同じ鍵になり、安いほうの立つ状態と比べて捨てられて、手順が見つからなかった（2026-12-12）
            if trio[0].won:
                path = []
                k = ('won',)
                while came[k][0] is not None:
                    path.append(came[k][1]); k = came[k][0]
                return list(reversed(path))
            pk = search.key(trio[0])
            if cost > best.get(pk, 1e18):
                continue
            for act in search.actions(trio[0]):
                qs = (apply_at(trio[0], act, 0.0), apply_at(trio[1], act, NEAR), apply_at(trio[2], act, -NEAR))
                if any(q is None for q in qs) or len(set(touched(q) for q in qs)) != 1 or len(set(q.won for q in qs)) != 1:
                    continue
                q0 = qs[0]
                if not q0.won and any(q.n != q0.n or abs(q.pos[0] - q0.pos[0]) > CLOSE or abs(q.pos[1] - q0.pos[1]) > CLOSE for q in qs[1:]):
                    continue
                c2 = cost + (1 if act[0] in ('walk', 'swalk') else jump_cost)
                if act[0] not in ('walk', 'swalk') and not q0.won and search.shaky(q0):
                    c2 += 200
                qk = ('won',) if q0.won else search.key(q0)
                if c2 < best.get(qk, 1e18):
                    best[qk] = c2
                    came[qk] = (pk, act)
                    tick += 1
                    heapq.heappush(heap, (c2, tick, qs))
        return None
    finally:
        sim.SPIKE_HALF = 0.3


def run_at(text, plan, d):
    """手順を当たり d で通しで打つ。(触れた順, ゴールしたか)"""
    p = search.settle(P(World(text)))
    seq = []
    for act in plan:
        p = apply_at(p, act, d)
        if p is None:
            return tuple(seq), False
        seq.extend(touched(p))
    return tuple(seq), p.won


def sure(name, text):
    """要るスイッチ・ボタンを踏む手と、踏まずに通る手の両方で0.1マスの余裕があるか"""
    plan = sure_plan(text)
    ok = plan is not None
    note = 'no plan'
    if ok:
        base = run_at(text, plan, 0.0)
        ok = base[1] and all(run_at(text, plan, d) == base for d in (NEAR, -NEAR))
        note = 'jumps=%d %s' % (sum(1 for a in plan if a[0] not in ('walk', 'swalk')), search.summarize(plan))
        PLANS[name] = plan
    print('    %-58s %s  %s' % (name + ': touch margin 0.1', note[:90], 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def plan_touches(name, text):
    """sure の手順で、スイッチやボタンに触れた手を書き出す（歩いて踏むか、まっすぐ跳んで触れるかを目で見るため）"""
    plan = PLANS.get(name)
    if not plan:
        return
    p = search.settle(P(World(text)))
    for act in plan:
        q = search.apply(p, act)
        got = touched(q)
        if got:
            print('      %-16s (%.2f,%.2f) -> (%.2f,%.2f) %s' % (act, p.pos[0], p.pos[1], q.pos[0], q.pos[1], ' '.join('%s%s' % (c, '+' if on else '-') for _, c, on in got)))
        p = q


# ---------------------------------------------------------------- 4-27 箱を柱の左へ通してから、右に傾ける（5番め。ファイル 4-4 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「柱は箱を止めるが、自分は通り抜けられる」。
#   レビューで「一本道でスイッチは1つ。柱を抜ける前に切るだけ」と言われた。
#   スイッチは3つ。右の < と > 、穴の左の < 。右の傾きを、トゲの天井の下をくぐる低い跳びと箱を柱へ寄せることの両方に使う。
# 2026-12-12 に実機で通らず直した。屋根の横の < に跳びながら触れる手が要り、実機では外れて柱の上のトゲに当たった。
#   右の < は床に置いて歩いて踏む。> は宙に置き、真下から跳んで触れる。傾きを消す < は穴の左の床に置いて歩いて踏む。
#   屋根を右へ1マス広げた。左に傾けると、箱は屋根の下で止まる。
#   屋根のふちのトゲは、箱から屋根へ跳ぶ線を決める。左に傾いて屋根の面を上る道も、このトゲで無くなる。
#   柱は4マスにして、上のトゲは天井のトゲの列に入れた。穴の左の床から歩いて落ちると、柱をすり抜けて箱に乗る。
# 2026-12-12 に柱の前の床のトゲを外した。1マスの足し物で道をふさいでいたため。
#   箱の無いまま柱に重なる所へ降りると、柱を右へ抜けて戻れる。箱が無いと G に届かないので、戻っても箱を呼び戻すしかない。
#   < を穴の上や床の真上へ移すと戻る道は消えたが、宙で < に触れる手が要るようになった。前の置き方に戻した。
# 2026-12-12 に星の道が実機で通らず、左の部屋を1マス広げた（20x8 から 21x8）。
#   星を取って左から箱に乗ると、柱に止められて箱の左半分にしか立てない。そこから跳ぶと、屋根のふちのトゲにかする。
#   ゴールの道は柱に重なって箱に降りるので、右の端から跳べていた。星の道だけが、トゲのふちすれすれの跳びになっていた。
#   箱の止まる所が屋根から1マス遠くなり、箱のまん中から跳ぶと屋根に乗る。左の端からだとトゲに当たり、右の端からだと屋根を越してトゲに降りる。
# 形: 一画面（21x8）。右に S の床と床の上の < 。S の右上の宙に > 。床の下は箱だけが通る低い通路で、箱は S の右下にある。
#     まん中は床の穴で、上はトゲの天井。穴の左に1マスの床と < 。穴の底と床の下のトゲは箱だけが抜ける。その左に一方通行の柱（[）。
#     左は箱の止まる所と星の部屋。G は部屋の屋根の上の天井のくぼみにある。
# 気づく: 箱は柱の右にある。> で右に傾くと箱は右の端へ流れ、柱には着かない。< なら柱を左へすり抜けて、屋根の下まで行く。
#         穴の上はトゲの天井で、ふつうの跳びは当たる。右に傾けた低い跳びなら、くぐって越えられる。越すと戻るのは難しい。
# 選ぶ: 穴を越すための > を、いつ入れるか。先に < で箱を柱の左へ通し、< を切ってから > にする。同じ傾きで箱が柱に止まる。
# やる: 床の < を踏んで箱を屋根の下まで送る。< を踏み直して切り、> の真下から跳んで右に傾ける。箱が柱に止まる。
#       右に傾いたまま低く跳んで穴の左の床に降り、< を踏んでまっすぐに戻す。床から歩いて落ちて箱に乗る。箱のまん中から屋根へ跳んで G に触れる。
# 素直な手: 穴を越すために、目の前の > にすぐ跳ぶ。箱は右の端へ流れ、端のボタンを踏んで左の扉が開く。
#           開いた扉に気を取られて穴を越すと、柱の左に箱が無い。屋根に届かない。柱に重なる所へ降りたときだけ右へ戻れる。
#           > と < を両方入れたままだと重力はまっすぐで、跳ぶとトゲの天井に当たる。
# トゲ: 穴の上の天井（6マス）、穴の底と左の床の下（4マス）、屋根のふち（1マス）。
# 星: 左の扉の奥（x=1, y=2）。箱が右の端のボタン 0 を踏むと扉が開く。
#     素直な手の「先に > を入れる」をしてから、< と > で箱を呼び戻す。もう一度柱へ寄せる。ゴールより切り替えが3回多い。
#     手数のいちばん少ない解き方も、この呼び戻しの道になる（触れる順の確かめ）。


def canvas(W, H):
    """外枠を含めた座標で組む。左の外枠が x=0、下の外枠が y=0"""
    cv = stagekit.Canvas(W - 2, H - 2)

    def put(x, y, ch):
        cv.put(H - 2 - y, x - 1, ch)

    def fill(x0, x1, y0, y1, ch='#'):
        for y in range(y0, y1 + 1):
            cv.span(H - 2 - y, x0 - 1, x1 - 1, ch)
    return cv, put, fill


cv, put, fill = canvas(21, 8)
fill(11, 11, 2, 2)                   # 穴の左の床（越した所）
fill(14, 19, 2, 2)                   # S の床。下は箱の通路（y=1）
fill(10, 13, 1, 1, 'X')               # 穴の底と、穴の左の床の下のトゲ。箱は抜ける
fill(9, 14, 5, 5, 'X')               # 穴の上のトゲの天井。ふつうの跳びは当たる
fill(9, 19, 6, 6)                    # 天井
fill(1, 8, 6, 6)                     # 左の天井
fill(9, 9, 1, 4, '[')                # 一方通行の柱。箱は右へ来ると止まり、自分は左へ抜ける
put(10, 3, '<')                       # 穴の左の床の左はし。歩いて踏むと傾きが消える
fill(1, 3, 4, 4)                     # 星の部屋の屋根。G の台になる（立つのは y=5）
put(2, 6, 'G')                       # 屋根の上の天井のくぼみ。屋根に乗って跳ぶと触れる
put(17, 1, 'B')                      # 箱は S の右下の通路
put(19, 1, '0')                      # 通路の右の端。箱だけが踏む
fill(2, 2, 1, 3, 'a')                # 星の扉
put(4, 4, 'X')                       # 屋根のふちのトゲ。箱のまん中から跳ぶ線を決める。左に傾いて屋根の面を上る道もふさぐ
put(1, 2, '*')
put(16, 5, '>')                      # 宙の >。真下から跳ぶと触れ、右へ流されて床に降りる
put(18, 3, '<')                      # 床の < 。歩いて踏む
put(15, 3, 'S')
t = stage('4-27', cv.text(), '> 0 < > > < <', obstacles='0', dead_ok=True)   # いちばん手数の少ない解は、素直な手の後に箱を呼び戻す道
sure('4-27', t)
plan_touches('4-27', t)
star_needs('4-27', t, {'no 0': [(19, 1, ' ')], 'no box': [(17, 1, ' ')]})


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


def changed(text, changes):
    rows = [list(r) for r in text.split(chr(10))]
    for x, y, c in changes:
        rows[len(rows) - 1 - y][x] = c
    return chr(10).join(''.join(r) for r in rows)


def leaks_without(name, text, label, changes, pred):
    """置いた物の役目を見せる。changes で外すと、pred(状態) の状態からゴールできるようになること（never_wins の逆）"""
    moves = search.explore(changed(text, changes))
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
        for prev in back.get(stack.pop(), ()):
            if prev not in good:
                good.add(prev)
                stack.append(prev)
    ok = bool(hit & good)
    print('    %-58s %s  %s' % (name + ': ' + label, '%d states can win' % len(hit & good), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def cancel_touch(name, text, label, changes, want):
    """sure の手順で、穴の左の < （x < 13 で触れる < ）にどの手で触れるか。want は 'walk' か 'jump'。
    穴の左の床があれば歩いて踏める。外すと、跳びながら宙で触れるしかなくなる（実機で着地がずれる手）"""
    t2 = changed(text, changes)
    plan = sure_plan(t2)
    how = 'no sure plan'
    if plan:
        p = search.settle(P(World(t2)))
        for act in plan:
            q = search.apply(p, act)
            if q.pos[0] < 13 and any(c == '<' for _, c, on in touched(q)):
                how = 'walk' if act[0] in ('walk', 'swalk') else 'jump'
                break
            p = q
    ok = how == want
    print('    %-58s %s  %s' % (name + ': ' + label, 'left < touched by ' + how, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def box_needed(name, text, changes, label):
    """changes で箱を外すとゴールできないこと。どの道でゴールしても、箱は柱の左にあること"""
    none = sum(1 for (p, a, q) in search.explore(changed(text, changes)) if q.won)
    won = [q for (p, a, q) in search.explore(text) if q.won]
    left = sum(1 for q in won if all(b[0] < 9 for b in q.boxes))
    ok = none == 0 and won and left == len(won)
    print('    %-58s %s  %s' % (name + ': ' + label, 'no box: %d wins, box left of the pillar in %d/%d wins' % (none, left, len(won)), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def roof_line(name, text, box, starts, want):
    """箱に乗って左へ跳び、屋根へ移る。starts の x から跳んだ結果が want（'roof' か 'dead'）になること。
    屋根のふちのトゲが、箱のどこから跳べば屋根に乗れるかを決めている"""
    got = []
    for x in starts:
        p = P(World(text))
        p.boxes, p.bv = [box], [(0.0, 0.0)]
        p.pos = (x, box[1] + 0.9)
        p = search.settle(p)
        q = search.apply(p, ('jumpwalk', -1)) if p else None
        got.append('dead' if q is None or q.dead else ('roof' if q.pos[1] > 4.5 else 'other'))
    ok = all(g == want for g in got)
    print('    %-58s %s  %s' % (name + ': ' + 'box to roof from x ' + ' '.join('%.1f' % x for x in starts), ' '.join(got), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_sure(name, text, goal_depth=0.8):
    """星を取ってからゴールする手順でも、当たりを ±0.1 変えた3つの世界で同じになること。star_sure.py と同じ見方。
    ゴールは goal_depth より深く重なったときに着いたと見る"""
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
        plan = sure_plan(text, limit=200000)
    finally:
        sim.P.step, search.key = base_step, base_key
    print('    %-58s %s  %s' % (name + ': star route, same in 3 worlds', search.summarize(plan) if plan else 'none', 'ok' if plan else 'NG'))
    stagekit.results.append(bool(plan))


LEFT_TILT = lambda q: q.pos[0] < 9 and q.sec[0] < 0
box_needed('4-27', t, [(17, 1, ' ')], 'the goal needs the box')
never_wins('4-27', t, 'left of the pillar while tilted left', LEFT_TILT, must_happen=False)
cancel_touch('4-27', t, 'far edge', [], 'walk')
cancel_touch('4-27', t, 'no far edge', [(11, 2, ' ')], 'jump')
leaks_without('4-27', t, 'no spike by the roof: goal without the box', [(4, 4, ' '), (17, 1, ' ')], LEFT_TILT)
roof_line('4-27', t, (8.0, 1.0), [7.0, 8.3], 'dead')
roof_line('4-27', t, (8.0, 1.0), [7.3, 7.5], 'roof')
star_sure('4-27', t)
star_extra('4-27', t, 2)
finish()
