import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2kit import *
import star_cost

# ---------------------------------------------------------------- 2-15 輪を回って同じスイッチを2度
# こちらで作った輪の面（2026-12-08）。星はマップの中に置いてある（stars.py ではない）。
# 2026-12-09 の夕方に直した。作者に「星に意味が無い」「何にも使わない空間を作らないで」と言われた。
#   前の星は右の壁を登った上の棚にあり、1回目に > を通って傾いたまま取れた。この面の「2度くぐって戻す」を使わなかった。
#   棚と、その上の誰も行かない空間を埋めた。天井は塔の上だけ2段あけ、ほかは跳ぶ高さのすぐ上まで下げた。
#   上の穴を右へ1マス広げた（7マス）。前は > に触れずに穴へ跳びこんで下の通路の右へ降りられ、星の辺りへ傾けずに行けた。
# 2026-12-11 に星を直した。作者に「二周するのめっちゃおもろい。星だけ本当にノーリスクで取れるからどうにかしたほうがいい。
#   星の場所次第では3、4周させれそうかなとか思った」と言われた。前の星 (20, 6) は2周目のあとに屋根から跳ぶだけで取れた。
#   > は1つなので、星の場所を変えるだけでは3周目は要らない（1周目と3周目は同じ所から同じ重さで始まる）。
#   そこで、傾きを戻した後だけ通れる帰り道を上に足した。面の上に2段ぶんの通路を足し、右の空間に段を2つ置いた（29x13）。
# 形 輪。上を右へ跳び、下の低い通路を左へ戻り、左の塔を登って同じ踏み切りへ帰る。カメラが追う広い面。
#    天井の上に、右から左へ通る低い通路がある。右の段から上がり、左の端の穴から初めの段へ落ちる。
# 気づく 宙の > は穴の上にあり、跳んで通るたびに切り替わる。立ったままでは触れないので、その場で踏み直せない。
#        1回目に通ると傾き、傾いたままでは右下のゴールの前のトゲを跳べない（低い天井の下で、右への跳びが0.4マスになる）。
# 選ぶ 傾いたまま右下で粘るか、下の通路を左へ戻るか。2周目はどこから踏み切るか（ふちぎりぎりだと > の上を越えて、傾いたまま着く）。
# やる 段のふちから跳んで > に触れ、流されて右へ着く。下の通路のトゲ2つを低く左へ跳び、縦穴で右へ跳んで塔の面に着いて登る。
#      塔からゆっくり降り、段のまん中から跳んでもう一度 > に触れる。傾きが戻って手前に落ちるので、屋根の下のトゲをふつうに跳んでゴールへ。
# 素直な手 傾いたまま屋根の下のトゲへ跳ぶと、ほとんど進まずに落ちる。塔から走って降りると、流されて穴に落ちる。
#          1回目に段の奥から跳ぶと、> に触れても穴を越えられない。
# トゲ 上の穴の底がそのまま下の通路の天井になる（傾けずに下の通路で跳ぶと当たる）。下の通路の床に2マスが2つ。屋根の下に2マス。
# 星 初めの段の真上、天井の穴の中 (9, 9)。始めから見えるが、段から跳んでも届かない。
#    2周目で傾きを戻したら、下の通路から屋根へ跳び上がり、右の段を2つ登って天井の上の通路へ入る。
#    通路を左へ走り、> の真上の3マスの穴を跳び越す。天井が低いので跳びは短い。落ちると、> に触れても触れなくても下のトゲに当たる。
#    左の端の穴へ落ちると星を取り、初めの段に戻る。そこからもう2周して、やっとゴールできる（> に4回触れる。寄り道は約10秒）。
#    傾いたままでは通路に上がれない（左への跳びが低い。右の壁から跳び離れても通路のふちに届かない）。
#
# 同じ > に2回触れる面。stagekit.order は切ったぶんを打ち消して数えるので、順の欄は空になる。触れた回数は下の twice で見る。
# 塔（4マス）は、傾ける前に左の縦穴へ降りられないようにする仕切り。外しても解けるが、縦穴に降りると出られなくなる（下の bypass）。
# 塔の上の天井は低くしてある。高いと塔の上から跳んで > まで届き、段の上で踏み切りを選ぶ所が要らなくなる。
# > に触れずに穴を渡れる跳びは無い（ふつうの跳びは 6.3 マス。ふちの近くから跳ぶと必ず > の当たりを通る）。
t = '''
#############################
#########                   #
#########                   #
#      ##* ####   #####     #
#                           #
#  ###                  ##  #
#  ###         >            #
#  ###                    ###
#  ###  S                   #
#  #########XXXXXXX    ######
#                           #
#                          G#
########XX###XX##########XX##
'''.strip('\n')
stage('s2-15', t, '', wide=True)
star_needs_switch('s2-15')
firm('s2-15')
# 帰り道（下の通路）をふさぐと解けない。2回目に > を通らないと終われない
stagekit.replaced('s2-15', MAPS['s2-15'], {'corridor closed': [(5, 1, '#'), (5, 2, '#')],
                                           'shaft closed': [(1, 3, '#'), (2, 3, '#')]})


def twice(name, text):
    """解く手順で > に触れた回数と、そのたびの入・切を出す。入れて、切って、ちょうど2回であること"""
    sol = search.plain(text) or search.search(text)[0]
    p = search.settle(P(World(text)))
    seq = []
    for act in sol:
        p = search.apply(p, act)
        seq += ['on' if e[3] else 'off' for e in p.log if e[0] == 'switch']
    ok = seq == ['on', 'off']
    print('    %-58s > %s  %s' % (name + ': same switch twice', ' '.join(seq), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def tilted_goal(name, text):
    """傾いたままゴールに触れる手が1つも無いこと（たどり着ける全部の状態から1手ずつ見る）"""
    bad = [q for (p, a, q) in search.explore(text) if q is not None and q.won and q.sec[0] != 0]
    ok = not bad
    print('    %-58s %s  %s' % (name + ': goal only when level', 'none tilted' if ok else 'tilted goal at (%.1f,%.1f)' % bad[0].pos, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def bypass(name, text):
    """> に1度も触れずにゴールする手が無いこと（たどり着ける全部の状態から1手ずつ見る）。
    傾いていないまま左の縦穴（x が3より左）に立つ状態が無いこと。塔を外すと、その状態ができること。
    下の通路は傾けないと抜けられない（天井のトゲに当たる）ので、傾ける前に縦穴へ降りるとやり直しになる。塔はそれを止めている"""
    def scan(t):
        free = level = False
        for (p, a, q) in search.explore(t):
            if q is None:
                continue
            free |= q.won and not q.on
            level |= not q.won and q.sec[0] == 0 and q.pos[0] < 3
        return free, level
    g = [list(r) for r in text.split(chr(10))]
    for r in range(5, 9):      # 塔（上から6〜9行め）
        for c in range(3, 6):
            g[r][c] = ' '
    free, level = scan(text)
    _, opened = scan(chr(10).join(''.join(r) for r in g))
    ok = not free and not level and opened
    print('    %-58s %s, %s, %s  %s' % (name + ': bypass', 'GOAL WITHOUT > NG' if free else 'no goal without >',
                                         'LEVEL IN THE SHAFT NG' if level else 'never level in the shaft',
                                         'no tower: level in the shaft' if opened else 'no tower: still never NG', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


twice('s2-15', MAPS['s2-15'])
tilted_goal('s2-15', MAPS['s2-15'])
bypass('s2-15', MAPS['s2-15'])


def star_gravity(name, text, want):
    """星に触れたときの重力が、いつも want(重力) を満たすこと（やられた手は数えない）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    base_step = P.step
    now, got = [], []

    def step(s):
        base_step(s)
        if any(stagekit.star_hit(s.pos, c, stagekit.STAR_R + 0.05) for c in stars_):
            now.append(s.gravity())
    P.step = step
    try:
        start = search.settle(P(World(text)))
        seen = {search.key(start)}
        queue, head = [start], 0
        while head < len(queue):
            p = queue[head]; head += 1
            for act in search.actions(p):
                del now[:]
                q = search.apply(p, act)
                if q is None:
                    continue
                got.extend(now)
                if q.won:
                    continue
                k = search.key(q)
                if k not in seen:
                    seen.add(k)
                    queue.append(q)
    finally:
        P.step = base_step
    ok = bool(got) and all(want(g) for g in got)
    kinds = sorted(set((round(g[0], 1), round(g[1], 1)) for g in got))
    print('    %-58s %s  %s' % (name + ': star gravity', 'gravity %s' % kinds, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_extra(name, text, at_least, clear=None, want=True):
    """星に触れてゴールするには、ゴールだけより at_least 回以上多くスイッチを切り替えること（star_cost.py と同じ数え方）。
    clear に (x, y) の一覧を渡すと、そこを空けた面で見る。want=False は「空けると星が取れない」ことを見る"""
    rows_ = [list(r) for r in text.split(chr(10))]
    for (x, y) in clear or ():
        rows_[len(rows_) - 1 - y][x] = ' '
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    best, via, n = star_cost.table(chr(10).join(''.join(r) for r in rows_).replace('*', ' '))
    notes, ok = [], bool(stars_)
    for xy in stars_:
        v = via.get(xy)
        good = (v is not None and v[0] - best[0] >= at_least) if want else v is None
        ok &= good
        notes.append('%s +%d switches, +%.1fs' % (xy, v[0] - best[0], v[1] - best[1]) if v else '%s cannot take' % (xy,))
    label = name + (': star extra switches' if clear is None else ': star without the step at %s' % (clear[0],))
    print('    %-58s %s  %s' % (label, ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def passage_level(name, text):
    """傾いたまま天井の上の通路（x が22以下、y が10以上）に立つ状態が無いこと"""
    bad = [q for (p, a, q) in search.explore(text) if q is not None and not q.won and q.sec[0] != 0 and q.pos[0] < 22.6 and q.pos[1] > 9.5]
    ok = not bad
    print('    %-58s %s  %s' % (name + ': passage only when level', 'never tilted' if ok else 'tilted at (%.1f,%.1f)' % bad[0].pos, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


star_gravity('s2-15', MAPS['s2-15'], lambda g: g[0] == 0)
passage_level('s2-15', MAPS['s2-15'])
star_extra('s2-15', MAPS['s2-15'], 2)
# 右の段は星のためのもの。1つでも外すと、通路へ上がれず星が取れない（ゴールは取れる）
star_extra('s2-15', MAPS['s2-15'], 0, clear=[(26, 5), (27, 5)], want=False)
star_extra('s2-15', MAPS['s2-15'], 0, clear=[(24, 7), (25, 7)], want=False)

finish()
