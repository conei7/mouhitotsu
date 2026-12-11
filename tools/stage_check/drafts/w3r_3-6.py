# ---------------------------------------------------------------- d3-6 1つの 0 が手前の戸を開け、次の戸を閉める（10番め。ファイル 3-6 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「ボタンは壁の外の宙。跳び降りて触る」。
#   批評は「1本道。跳び降りてボタンに触り、上り直すのを3回くり返すだけ」。0 をみな同じ番号にして、押すたびに通れる戸が移るようにした。
#   跳び降りる線の上に、高さの違う 0 と 1 を置いた。高い所から跳ぶと 1 に当たる。前のファイル 3-6 は広い面だった。一画面にした。
# 形: 縦の壁が3枚あり、一画面を4つの部屋に分ける。どの壁も上の端が戸。
#     左と右の壁の戸（a）とまん中の壁の戸（k）は、同じ 0 で逆に開け閉めする。部屋ごとに宙の 0 が1つある。
#     まん中の壁の下の端は 1 で消える面（b）で、その下にトゲがある。床はトゲ。
#     右の部屋の下に、星の小部屋と G の小部屋が並ぶ。星のふた（k）と G のふた（a）も、同じ 0 で逆に開け閉めする。
# 気づく: 0 を押すたびに、開いている戸が1枚ずつ移る。部屋の 0 を押さないと、次の壁を越えられない。
# 選ぶ: まん中の壁のどの高さから跳び降りるか。着いた所から跳ぶとトゲへ落ちる。それより高い所から跳ぶと 1 に当たる。
#       1 に当たると、着くはずの下の面が消えて落ちる。着いた所より下へ歩いて、低い所から跳ぶ。
# やる: > を取って左の壁を上り、跳び降りて左の 0 を押す。開いた戸を越えてまん中の壁に着く。
#       壁を下へ歩き、低い所から小さく跳んで 0 を押す。上って開いた戸を越え、右の壁から跳び降りて 0 を押す。開いた右の戸を越えて G の小部屋へ降りる。
# 素直な手: まん中の壁に着いてすぐ大きく跳ぶと、トゲへ落ちる。上って跳ぶと 1 に当たり、下の面が消えて落ちる。
# トゲ: 床と、まん中の壁の下の端。跳び降りる高さを決める。
# 星: (15, 7)。右の部屋の下の小部屋。右の部屋の宙の 0 を押すと星のふたが開き、G のふたと戸が閉まる。
#     星を取ってから、もう一度押して G のふたを開ける。ゴールよりボタンを2回多く押す。
#     まん中の部屋の 1 と右の部屋の宙の 0 は、ゴールに要らない。1 は触れると落ちるわな。右の宙の 0 は触れると G のふたが閉まる。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3kit import *
import star_cost

H = 15
y = rows(H)
c = Canvas(17, H)
c.put(y(1), 0, '>')
c.put(y(1), 3, 'S')
c.box(y(11), y(1), 4, 4)            # 左の壁
c.box(y(15), y(12), 4, 4, 'a')      # 左の壁の戸（初めは閉じている）
c.box(y(11), y(7), 9, 9)            # まん中の壁
c.box(y(15), y(12), 9, 9, 'k')      # まん中の壁の戸（初めは開いている）
c.box(y(6), y(2), 9, 9, 'b')        # まん中の壁の下の面（1 で消える）
c.put(y(1), 9, 'X')                 # まん中の壁の下の端のトゲ
c.box(y(11), y(1), 13, 13)          # 右の壁
c.box(y(15), y(12), 13, 13, 'a')    # 右の壁の戸
c.box(y(6), y(1), 14, 16)           # 右の部屋の床の台
c.put(y(7), 15, '#')                # 星の小部屋と G の小部屋の仕切り
c.put(y(8), 14, 'k')                # 星のふた
c.box(y(8), y(8), 15, 16, 'a')      # G のふた
c.put(y(7), 14, '*')
c.put(y(7), 16, 'G')
c.put(y(11), 0, '0')                # 左の部屋の 0
c.put(y(9), 5, '1')                 # おとりの 1。まん中の壁の上のほうから跳ぶと当たる
c.put(y(4), 7, '0')                 # まん中の部屋の 0
c.put(y(3), 11, '0')                # 右の部屋の 0
c.put(y(10), 14, '0')               # 星の 0。ゴールには要らない
MAP = pits(c.text(), range(4, 14))  # 床のトゲ


def drop_each_want(name, text, want):
    """スイッチとボタンを1個ずつ外して解く。want は (x, y) → True（要る）か False（おとり。外しても解ける）"""
    notes, ok = [], True
    for (x, yy, ch, sol) in search.drop_each(text):
        need = want.get((x, yy), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s' % (ch, x, yy, ('needed' if need else 'decoy') if good else 'NG'))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_extra(name, text, at_least):
    """星に触れてゴールするには、ゴールより at_least 回以上多くボタンやスイッチを切り替えること（star_cost.py と同じ数え方）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    best, via, n = star_cost.table(text.replace('*', ' '))
    notes, ok = [], bool(stars_)
    for xy in stars_:
        v = via.get(xy)
        good = v is not None and v[0] - best[0] >= at_least
        ok &= good
        notes.append('%s +%d presses, +%.1fs' % (xy, v[0] - best[0], v[1] - best[1]) if v else '%s cannot take' % (xy,))
    print('    %-58s %s  %s' % (name + ': star extra presses', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def middle_drops(name, text):
    """まん中の壁に着いた所から大きく跳ぶとやられる。着いた所から壁の上の端までは、どこから跳んでもやられる。上のほうでは 1 に当たる。
    0 だけを押して生きて降りられる高さは、着いた所より下にしかない"""
    sol = search.plain(text) or search.search(text)[0]
    p = search.settle(P(World(text)))
    for a in sol:
        p = search.apply(p, a)
        if abs(p.pos[0] - 9.1) < 0.1:
            break
    arrive = p.pos[1]
    dead_here = search.apply(p, ('jumpwalk', -1)) is None
    # 面を上下に歩いて、高さごとに大きく跳んで触れる物を見る
    seen, front = {}, [p]
    while front:
        nxt = []
        for q in front:
            for d in (('walk', 1), ('walk', -1)):
                r = search.apply(q, d)
                if r is None or abs(r.pos[0] - 9.1) > 0.05 or r.n != (-1.0, 0.0):
                    continue
                k = round(r.pos[1] * 4)
                if k not in seen:
                    seen[k] = r
                    nxt.append(r)
        front = nxt
    good, one, alive_above = [], [], []
    for k in sorted(seen):
        q = seen[k]
        r = search.clone(q)
        r.h, r.jq = -1, 0
        pressed = []
        for i in range(600):        # 大きく左へ跳び、着くかやられるまで。触れたボタンを覚える
            r.step()
            if i == 0:
                r.h = 0
            pressed += [e[2] for e in r.log if e[0] == 'button']
            r.log = []
            if r.dead or (r.gr and i > 3):
                break
        if not r.dead and pressed == [0]:
            good.append(q.pos[1])
        if not r.dead and arrive - 0.05 <= q.pos[1] < 11.7:   # 着いた所から壁の上の端まで（戸の面より下）
            alive_above.append(q.pos[1])
        if 1 in pressed:
            one.append(q.pos[1])
    ok = bool(dead_here and good and max(good) < arrive and one and min(one) > arrive - 1.5 and not alive_above)
    print('    %-58s arrive %.1f dead=%s, only 0 from %s, 1 from %s, alive above %s  %s' % (
        name + ': big drops from the middle wall', arrive, dead_here,
        '%.1f..%.1f' % (min(good), max(good)) if good else '-', '%.1f..%.1f' % (min(one), max(one)) if one else '-',
        alive_above or '-',
        'ok' if ok else 'NG'))
    stagekit.results.append(ok)


t = stage('d3-6', MAP, '> 0', each=False)   # 続けて押す同じ 0 は、order が打ち消して1つに数える
drop_each_want('d3-6', t, {(6, 9): False, (15, 10): False})
middle_drops('d3-6', t)
star_needs('d3-6', t)
star_extra('d3-6', t, 2)
finish()
