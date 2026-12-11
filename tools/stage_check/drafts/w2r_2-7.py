# ---------------------------------------------------------------- d2-07 ^ で真横へ落ちる向きは、そのときの横で決まる（10番め。ファイル 2-7 の作り直し）
# 2026-12-11 に作り直した。前の面は「傾けた跳びで10マス先へ」の広い面で、作者に★/★と言われた。
#   「星を取らせた後はやる気がない。単調。上のルートは頭が悪そう。ちょっと飛び出したトゲも統一感がなくて気持ち悪い」。
#   同じ日の下書き（宙の > にもう一度触れて切る）は、15番めと考えが重なったので捨てた。
#   8番めで「右を入れて上を足すと真横へ落ちる」、9番めで「左を2つ重ねる」を教わった後の面。
# 形: 一画面（22x12）。上に横長の通路があり、左の端の壁に G。通路の下の左半分はトゲの床。
#     通路の床は3本の塔（左から T・U・右の塊）の上。T の上の左の端に ^。
#     T と U の間の縦穴（幅3）の底に S、宙のまん中に >。T の右の面の下半分はトゲ。
#     U と右の塊の間の縦穴の底に <、右の塊の左の面（高さ6）にもう1つ <。通路の右の端の壁はトゲ。
# 無重力にしない: ^ は T の上にしか無い。T の上へは、右か左が入っていて面を登れるときしか行けない。
#     平らになるのは S の縦穴にいるときと、右の縦穴で < を1つだけ踏んだときで、どちらも縦穴から出られない。
# 気づく: ^ を踏むと真横へ落ちる。右が入っていれば右へ落ちて、通路の右の端のトゲに当たる。
#         左へ落ちて G へ行くには、左が入っていなければならない。右が1つ入っているので、< は2つ要る。
# 選ぶ: ^ を踏む前に < を2つ踏む。右の縦穴の < は、壁の上のほうを先に、床のほうを後に踏む。
# やる: > に跳んで触れ、U の左の面を登り、通路を右へ渡って右の縦穴へ下りる。右の壁を下りる途中の < で平らになって落ち、
#       床の < で左へ傾く。U の右の面を登り、通路を左へ流れて縦穴を越え、T の右の面に着いて登る。^ を踏んで左へ飛ぶ。
# 素直な手: > を踏んで U を登ると、すぐ左に T と ^ が見える。跳び移って ^ を踏むと右へ飛び、トゲに当たる。
#           右の縦穴で床の < を先に踏むと、平らになって壁の < に届かず、U も登れない（床の < をもう一度踏んでやり直す）。
# トゲ: 通路の下の左半分の床（7マス）。T の右の面の下（4マス）。通路の右の端の壁（2マス）。
# 星: まだ置いていない。3つめの < を鍵にすると、< がどれでも2つで足りて ^ も要らなくなる（調べた範囲では、決まりを守る置き場が無い）。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2kit import *

c, at, rect = grid(22, 12)
rect(1, 7, 1, 7)                     # 通路の下の左。埋める
rect(1, 7, 8, 8, 'X')                # 通路の下のトゲの床。左へ飛ぶ線はこの上を通る
rect(8, 10, 1, 8)                    # T
rect(11, 11, 1, 4, 'X')              # T の右の面の下のトゲ。左で縦穴の底へ下りられない
rect(14, 16, 1, 8)                   # U
rect(20, 20, 1, 8)                   # 右の塊
rect(20, 20, 9, 10, 'X')             # 通路の右の端のトゲ。右へ飛ぶとここに当たる
at(8, 9, '^')                        # T の上の左の端
at(1, 9, 'G')
at(12, 1, 'S'); at(12, 4, '>')       # S の縦穴（幅3）。宙の > はまん中。その場で跳ぶと触れ、両側の面からは触れない
at(19, 6, '<')                       # 右の塊の左の面。右で壁を下りると触れて平らになり、落ちる
at(17, 1, '<')                       # 右の縦穴の床
stage('d2-07', c.text(), '> < < ^')
no_zero_g('d2-07', MAPS['d2-07'])
firm('d2-07')


def goal_only_left(name, text):
    """ゴールに触れたときは、どれも ^ が入っていて、左へ落ちている（横が左、縦が0）こと"""
    bad = [q.pos for (p, a, q) in search.explore(text)
           if q is not None and q.won and not (q.sec[0] < 0 and q.sec[1] == 1)]
    ok = not bad
    print('    %-58s %s  %s' % (name + ': goal only when falling left', 'left and ^ only' if ok else 'goal at (%.1f,%.1f) NG' % bad[0], 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def right_trap(name, text):
    """右が入ったまま ^ を踏む手があり、どれもやられること（素直な手のわな）"""
    base = P.step
    start = search.settle(P(World(text)))
    seen = {search.key(start)}
    queue, head = [start], 0
    died = lived = 0
    while head < len(queue):
        p = queue[head]; head += 1
        for act in search.actions(p):
            box = []

            def st(s, box=box):
                n0 = len(s.log)
                base(s)
                box.extend(e for e in s.log[n0:] if e[0] == 'switch' and e[2] == '^' and e[4][0] > 0)
            P.step = st
            try:
                q = search.apply(p, act)
            finally:
                P.step = base
            if box:
                if q is None:
                    died += 1
                else:
                    lived += 1
            if q is None or q.won:
                continue
            k = search.key(q)
            if k not in seen:
                seen.add(k)
                queue.append(q)
    ok = died > 0 and lived == 0
    print('    %-58s %s  %s' % (name + ': ^ while tilted right', '%d ways, all die' % died if ok else 'died %d, lived %d NG' % (died, lived), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def floor_first(name, text, wall, floor):
    """右の縦穴で床の < を先に踏むと、< を切らないかぎり解けないこと（踏む順で、途中の向きが変わる）"""
    start = search.settle(P(World(text)))
    seen = {search.key(start)}
    queue, head, won = [start], 0, False
    while head < len(queue) and not won:
        p = queue[head]; head += 1
        for act in search.actions(p):
            q = search.apply(p, act)
            if q is None:
                continue
            if any(e[0] == 'switch' and e[2] == '<' and not e[3] for e in q.log):
                continue
            if q.on.get(wall) and not p.on.get(floor) and not q.on.get(floor):
                continue                     # 壁の < を先に踏む手を除く
            if q.won:
                won = True
                break
            k = search.key(q)
            if k not in seen:
                seen.add(k)
                queue.append(q)
    ok = not won
    print('    %-58s %s  %s' % (name + ': floor < first', 'stuck (%d states)' % len(seen) if ok else 'solvable NG', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


goal_only_left('d2-07', MAPS['d2-07'])
right_trap('d2-07', MAPS['d2-07'])
floor_first('d2-07', MAPS['d2-07'], (19, 6), (17, 1))
finish()
