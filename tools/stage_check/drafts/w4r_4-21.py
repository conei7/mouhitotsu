# ---------------------------------------------------------------- d4-21 2段の箱を右へ傾けて分け、壁から跳んで > と < を一度に切り替える（21番め。ファイル 4-21 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「2段の箱を踏み台にしてから、上の箱だけを送る」。
#   レビューで「自然な手がそのまま答えで、4-4 の『箱を踏み台にしてから送る』の繰り返し」と言われた。
# 形: 一画面（21x13）。左の上にゴールの部屋があり、扉 b・a が並ぶ。その下は左の大きな塊で、塊の下に箱だけが通る低い通路（奥に 1）。
#     まん中に2段の箱と、その上の縦の空間。空間の宙に < と > が並ぶ。空間の右は高い壁で、壁の上の端に小さなくぼみがある。
#     右は S のいる低い通路。通路の先は1段高く、その上が箱だけの低い通路（トゲと 0）。通路の先は穴。
# 気づく: 扉は 0 と 1 で開く。0 は右の低い通路、1 は左の低い通路の奥にあって、どちらも箱でしか押せない。
#         宙の < と > は、2段の箱の上から跳ばないと届かない。
# 選ぶ: 箱の上で、< と > のどちらを先に使うか。
#       右へ傾けると右の段が下の箱を止め、上の箱だけが右の通路へ入る。左へ傾けると塊の張り出しが上の箱を止め、下の箱だけが左へ行く。
#       どちらに傾けても段はばらけ、もう床からは宙のスイッチに届かない。右へ傾けたあとは、右の壁に立てる。
# やる: 箱の上から > に触れる。上の箱は 0 を押して穴へ行き、下の箱は段の前に残る。
#       右の壁に立ち、壁から左上へ跳んで > と < を続けて通る。> が切れて < が入り、左へ傾く。
#       下の箱が左の通路を滑って 1 を押す。左へ傾いたまま塊の右の面を上り、扉を抜けて G へ。
# 素直な手: G は左にあるので、箱の上から < に触れる。下の箱は 1 を押す。上の箱は張り出しに残って 0 を押せない（R でやり直す）。
#           右の壁から低く跳ぶと > だけが切れ、平らに戻って床へ下りる。床からは < に届かない（R でやり直す）。
# トゲ: 右の通路の口と、左の通路の床。どちらも箱だけを通し、プレイヤーが自分で 0 や 1 を押しに入る道をふさぐ。
#       右の壁の上のほうに1マスのくぼみ。星のくぼみへ上る線を決める。
# 星: (11, 11)。右の壁の上の端のくぼみ。右へ傾いて壁を上り、すぐ下のトゲのくぼみをかすめて跳び込む。
#     トゲの当たりを0.1マス広げると届かない（下の star risk）。取ったら壁を下り、> と < を通る高さから跳び直す。寄り道は1.3秒。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w4kit import *

MAP = '''
#####################
#  ba      *#########
# Gba     X##########
#####     ###########
#####     ###########
#####     ###########
##### < > ###########
#####     ###########
#####     ###########
#####     ###########
#####   B       X 0 #
#1XX    B     S#### #
#####################'''

t = stage('d4-21', MAP, '> 0 > < 1', dead_ok=True, each=False)   # 要るものは下で見る


def needed_each(name, text, want):
    """スイッチ・ボタン・箱を1個ずつ外して解く。want は (x, y) → True（要る）か False（おとり）。
    要るものは外すと解けず、おとりは外しても解けること"""
    notes = []
    ok = True
    for (x, y, c, sol) in search.drop_each(text):
        need = want.get((x, y), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s%s' % (c, x, y, 'needed' if need else 'decoy', '' if good else ' NG'))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


needed_each('d4-21', t, {})
star_needs('d4-21', t, {'no >': [(8, 6, ' ')]})


def star_risk(name, text, fat):
    """星へ行く道がトゲの近くを通ること。トゲの当たりを fat にすると、星に触れて生きている手が無い"""
    rows = text.strip('\n').split('\n')
    H = len(rows)
    cells = [(x, H - 1 - r) for r, line in enumerate(rows) for x, c in enumerate(line) if c == '*']
    base, thin = sim.P.step, sim.SPIKE_HALF
    hit = []

    def step(s):
        base(s)
        if not s.dead and any(stagekit.star_hit(s.pos, c) for c in cells):
            hit.append(1)
    sim.P.step, sim.SPIKE_HALF = step, fat
    try:
        start = search.settle(sim.P(sim.World(text)))
        seen, queue, touched = {search.key(start)}, [start], False
        while queue and not touched:
            p = queue.pop()
            for act in search.actions(p):
                del hit[:]
                q = search.apply(p, act)
                if q is None:
                    continue
                if hit and not q.dead:
                    touched = True
                    break
                if not q.won and not q.dead and search.key(q) not in seen:
                    seen.add(search.key(q))
                    queue.append(q)
    finally:
        sim.P.step, sim.SPIKE_HALF = base, thin
    ok = not touched
    print('    %-58s %s  %s' % (name + ': star risk', 'spikes %.2f star %s' % (fat, 'touched NG' if touched else 'out of reach'),
                                'ok' if ok else 'NG'))
    stagekit.results.append(ok)


star_risk('d4-21', t, 0.55)


def right_first(name, text):
    """届く状態と手を全部並べて見る。
    - 2段の箱がそろっているうちに左へ傾けると、その後はどうやってもゴールできない
    - 右へ傾いたあとで > だけを切って平らに戻すと、その後はどうやってもゴールできない
    - ゴールに触れるときは、0 と 1 が押されていて、左へ傾いている"""
    moves = search.explore(text)
    back, good = {}, set()
    for p, a, q in moves:
        if q.won:
            good.add(search.key(p))
        else:
            back.setdefault(search.key(q), set()).add(search.key(p))
    stack = list(good)
    while stack:
        for k in back.get(stack.pop(), ()):
            if k not in good:
                good.add(k)
                stack.append(k)

    def stacked(s):
        return all(abs(b[0] - 8) < 0.3 for b in s.boxes)
    wins = [(p, q) for p, a, q in moves if q.won]
    odd = [q for p, q in wins if not (q.tog.get(0) and q.tog.get(1)) or q.sec[0] >= 0]
    left = [q for p, a, q in moves if not q.won and stacked(p) and p.sec[0] == 0 and q.sec[0] < 0]
    flat = [q for p, a, q in moves if not q.won and p.sec[0] > 0 and q.sec[0] == 0]
    bad = [q for q in left + flat if search.key(q) in good]
    ok = bool(wins) and not odd and bool(left) and bool(flat) and not bad
    print('    %-58s %d wins, %s; left first %d, > alone %d, %s  %s' % (
        name + ': right first, then both at once', len(wins), 'odd win NG' if odd else '0 and 1 pressed, tilted left',
        len(left), len(flat), 'some still solvable NG' if bad else 'never solvable after', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


right_first('d4-21', t)
finish()
