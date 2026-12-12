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


def sure_plan(text, jump_cost=30, limit=60000, walk_switches=False):
    """3つの世界で同じ手を同時に打ち、どの手でも触れるものと着く所が3つとも同じになる手順を探す。
    数え方は search.plain と同じ（歩き1、跳び30、ふちに降りる跳びは+200）。
    walk_switches=True なら、プレイヤーが跳んでいる手では重力スイッチに触れさせない（ボタンはよい）"""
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
                if walk_switches and act[0] not in ('walk', 'swalk') and any(
                        e[0] == 'switch' and e[5] == 'player' for e in q0.log):
                    continue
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


def sure(name, text, walk_switches=False):
    """要るスイッチ・ボタンを踏む手と、踏まずに通る手の両方で0.1マスの余裕があるか"""
    plan = sure_plan(text, walk_switches=walk_switches)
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


# ---------------------------------------------------------------- 4-28 帰ってくる箱が0を踏むので、扉を先に閉めておく（10番め。ファイル 4-6 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「右スイッチを2回踏むと、箱が帰ってくる」。
#   レビューで「一本道で、> を2回押すだけ」と言われた。呼び戻しは前の面と同じにして、帰り道にボタンを足した。
# 2026-12-12 に実機で通らず直した。宙の > に跳びながら触れる手が要り、実機では弧がずれて落ちた。
#   > は橋の右の端に置き、壁に向かって歩いて踏む。S も橋の上に置いた。
#   箱の通り道は橋の下に閉じた。プレイヤーは入れないので、通り道とトンネルのトゲは外した。
#   橋を左へ延ばした。左の床から跳ぶと、トゲの棒を越えて橋に乗れる。
#   棒の左の床にトゲを置いた。右に傾いたまま橋から左へ跳ぶと、このトゲに当たる。
#   星は左の上の天井のくぼみへ移した。
# 形: 一画面（24x7）。右は橋で、上に S と右の端の > がある。橋の下は箱の通り道で、奥に < がある。
#     左へ戻る途中に扉 k（開いている）と箱のボタン 0 があり、上はトゲの棒。左の宙にもう1つの 0 がある。
#     G は左の端の宙で、箱に乗らないと届かない。
# 気づく: > を入れると箱は奥へ流れ、< に触れて止まる。> を切ると < だけが残り、箱は左へ帰ってくる。
#         帰り道の 0 は扉 k とつながっている。箱が踏むと k が切り替わる。
# 選ぶ: 箱を呼び戻す前に、左の宙の 0 で k を閉めておくか。閉めると箱の道をふさぐように見える。
#       閉めておけば、帰ってきた箱が 0 を踏んで k を開け直す。箱は左の端まで行く。
# やる: > を踏んで箱を奥へ送る。左へ跳んで宙の 0 を押し、k を閉める。橋へ戻って > を踏み直す。
#       箱が左の端まで帰ったら、箱に乗って G へ跳ぶ。先に 0 を押してから > を2回踏んでもよい。
# 素直な手: 前の面と同じに、> を入れてすぐ切る。帰ってきた箱が 0 を踏んで k が閉まり、箱はトゲの棒の下で止まる。
#           詰みではない。左の 0 で k を開けてから > を入れ直して切る。箱は 0 を2回踏んで帰ってくる。
# トゲ: 通路の上の棒（3マス）と、棒の左の床（1マス）。
#   棒が無いと、自分で通路に下りて箱の 0 を踏める。左の宙の 0 が要らなくなる（下で確かめる）。
#   床のトゲが無いと、右に傾いたまま左へ渡れる。傾いた跳びは高く、箱が無くても G に届く（下で確かめる）。
# 星: 左の上の天井のくぼみ（x=5, y=5）。左右の天井の出っ張りで、橋からも左の端の箱からも届かない。
#     左の端へ帰った箱を、k を閉めてから > でもう一度右へ流す。箱は k の前で止まり、乗って跳ぶと届く。
#     箱を左の端へ戻すには、もう一度奥へ送って呼び戻す。ゴールより切り替えが6回多い。


def canvas(W, H):
    """外枠を含めた座標で組む。左の外枠が x=0、下の外枠が y=0"""
    cv = stagekit.Canvas(W - 2, H - 2)

    def put(x, y, ch):
        cv.put(H - 2 - y, x - 1, ch)

    def fill(x0, x1, y0, y1, ch='#'):
        for y in range(y0, y1 + 1):
            cv.span(H - 2 - y, x0 - 1, x1 - 1, ch)
    return cv, put, fill


cv, put, fill = canvas(24, 7)
put(1, 5, 'G')                       # 左の端の宙。箱に乗らないと届かない
fill(3, 4, 5, 5); put(7, 5, '#')     # 天井の出っ張り。星の左右をふさぐ
put(5, 4, '0')                       # 左の宙の 0（自分が押す）。歩くだけでは触れない
fill(9, 11, 2, 2, 'X')               # 箱の通路の上のトゲの棒
put(8, 1, 'X'); put(9, 1, 'k'); put(11, 1, '0')   # 床のトゲ、扉 k、箱だけが踏む 0
fill(12, 18, 2, 2); fill(19, 22, 2, 5)   # 橋と右の壁。下は箱だけが通る
put(20, 1, '<'); put(16, 1, 'B')     # 箱の通り道の奥の <
put(15, 3, 'S'); put(18, 3, '>')     # 橋の右の端の >。壁に向かって歩いて踏む
put(5, 5, '*')
t = stage('4-28', cv.text(), '0 > < > <', dead_ok=True, each=False)
sure('4-28', t, walk_switches=True)
plan_touches('4-28', t)


def needed_each(name, text, want):
    """スイッチとボタンを1つずつ外して解く。want は (x, y) → True（要る）か False（じゃまをするために置いた）。
    0 が2つあり、要る 0 と箱がじゃまをする 0 を stagekit の obstacles では分けられないので使う（world2.py と同じ）"""
    notes = []
    ok = True
    for (x, y, c, sol) in search.drop_each(text):
        need = want.get((x, y), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s' % (c, x, y, ('needed' if need else 'in the way') if good else 'NG'))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def solvable_with(name, text, label, changes):
    """マスを置き換えた面が解けること。置いた物の役目を見せるために使う"""
    rows = [list(r) for r in text.split(chr(10))]
    for x, y, c in changes:
        rows[len(rows) - 1 - y][x] = c
    sol = search.search(chr(10).join(''.join(r) for r in rows))[0]
    print('    %-58s %s  %s' % (name + ': ' + label, search.summarize(sol) if sol else 'unsolvable', 'ok' if sol else 'NG'))
    stagekit.results.append(sol is not None)


def naive_recall(name, text):
    """素直な手（左の 0 を押さずに > を入れて切る）で、箱が扉の前（x=10）に止まる。そこからでもまだ勝てる"""
    moves = search.explore(text)
    back, wins, hit = {}, set(), set()
    for (p, a, q) in moves:
        pk = search.key(p)
        if q.won:
            wins.add(pk)
            continue
        qk = search.key(q)
        back.setdefault(qk, set()).add(pk)
        if any(abs(b[0] - 10) < 0.3 for b in q.boxes):
            hit.add(qk)
    good, stack = set(wins), list(wins)
    while stack:
        k = stack.pop()
        for prev in back.get(k, ()):
            if prev not in good:
                good.add(prev)
                stack.append(prev)
    ok = bool(hit) and bool(hit & good)
    print('    %-58s %s  %s' % (name + ': box stopped at the door', '%d states, %d can still win' % (len(hit), len(hit & good)), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


needed_each('4-28', t, {(11, 1): False})
star_needs('4-28', t, {'no box': [(16, 1, ' ')], 'no >': [(18, 3, ' ')]})
solvable_with('4-28', t, 'no bar, no left 0', [(9, 2, ' '), (10, 2, ' '), (11, 2, ' '), (5, 4, ' ')])
solvable_with('4-28', t, 'no floor spike, no box', [(8, 1, ' '), (16, 1, ' ')])
naive_recall('4-28', t)
star_extra('4-28', t, 2)

finish()
