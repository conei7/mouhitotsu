# ワールド2（重力）の面を書き出し、解けること・触れる順・置いたものが全部要ることを確かめる
# 使い方: python tools/stage_check/world2.py Assets/Maps/World2 [手順を書き出すファイル]
#
# ワールド2の決まり（stage.py で測った値。マスは1マス）
# - 使うのは左右の重力スイッチ。上スイッチを置くのは、上が入っている間は左右の数が必ず違う所だけ（無重力にしない）。
#   ボタン・切り替え壁・箱は出さない。
# - 右を足すと、床と「左を向いた面」に立てる。右の壁だけでなく、崖や柱の左の面も歩いて上がれる。
#   柱の上を左へ歩くと、左のふちを回り込んで左の面を下る。左を足したときは左右が逆になる。
# - 右1つで跳ぶ。右へ走って跳ぶと約10マス先・高さ3.4。その場で跳ぶと高さ1.5。左へ跳ぶと約3マス先・高さ0.4（低い跳び）。
# - 右2つで跳ぶ。右へ走って跳ぶと約23マス先・高さ2.4で、ほとんど落ちずにまっすぐ飛ぶ。左へはほとんど跳べない。
# - 天井が低いと、跳んで頭を打ったところで跳びが短くなる。走って右へ跳んだときの長さは次のとおり。
#     上の空きが2段  ふつう2.6  右1つ0.4  右2つ1.5
#     上の空きが3段  ふつう4.2  右1つ2.5  右2つ9.6
#     上の空きが4段  ふつう6.1  右1つ6.5  右2つ22.8
#     上の空きが5段  ふつう6.1  右1つ10   右2つ22.8
# - 右1つで足場のふちから歩いて出ると、斜めに流れて落ちる。ふちから横へ d 進むと約0.6d 下がる。
#   ゆっくり歩いて出ると約0.8d、跳ぶと高さ3.2まで上がってから約0.45d ずつ下がる。どれもほぼまっすぐな線。
#   ふちからはみ出して止まり、その場で跳ぶと、約1.0d ずつ下がる（ゆっくり出るより急）。
#   天井の低い横穴の出口で跳ぶと、頭を打って急な線で出る。ゆっくり出たのと同じような高さに着く。
# - 宙に浮いたスイッチに跳んで触れると、その場で重力が変わり、そのときの速さのまま流される。
#   宙のスイッチは床から2マス上なら、歩いても触れず、跳ぶと触れる。
# - 壁を上がりながらトゲを跳び越すことはできない。上りの跳びは壁から0.4マスしか離れない。
#   右の壁の上で下へ跳ぶと、壁から3.4マス離れて、約9.6マス下で壁に戻る。右2つなら約3.4マス下、右3つなら約2.2マス下。
#   上へ跳ぶと、右1つで約3.0マス、右2つで約2.2マス上がる。ゆっくり下へ跳ぶと、右1つでも約1.5マスしか下がらない。
# - 壁の横穴（窓）を歩いて出た線で通すなら、窓の高さを3マス以上にする。2マスだと、トゲを0.15マス太らせた確かめで窓の下のふちに触れる。
# - スイッチはもう一度触れると切れる。逆向きを足しても打ち消せる。続けて触れられるのは1秒たってから。
#
# 実機（Editor の Play）で計算の手順どおりに動かして分かったこと（2026-12-04）
# - 実機の当たり判定は stage.py より0.02広い（Physics2D の defaultContactOffset）。
# - 天井に頭を打つと、実機は stage.py より1コマ早く落ち始める。頭を打ってからスイッチに触れる跳びは、実機では0.2マスほど低く通って外れる。
# - 幅1マスのくぼみには、歩きながら跳んでも入れない。くぼみの角に引っかかる。まっすぐ上に跳んでも、入れる幅は0.1マスしかない。
#   stage.py は角を回り込んで入れてしまう（corner）。実機にはこの回り込みが無い。
# - そのため、要るスイッチは跳べば頭を打つ前に触れる所に置く。宙に浮かせるか、壁のつけ根に置く。くぼみに入れるなら2マス幅以上にする。
# - 右2つで低い天井の下を跳ぶと、頭を打つコマで長さが変わる。体を0.02広げると、上の空きが3段の通路で9.6マスが8.1マスに縮む。
#   降りる足場は5マスほど取り、短い跳びでも長い跳びでも足場に降りるようにする。
# - 確かめ方は firm() に書いた。トゲを0.15マス太らせても解けること（margin）と、Editor がなぞる手順がずれに強いこと（robust）を見る。
#   robust は、スイッチの当たりを ±0.1、体を +0.02、トゲを +0.15、踏み切りを面に沿って ±0.1 ずらして、同じ手順で同じスイッチに触れてゴールできるかを見る。
#   頭を打ってから触れる跳びと、角の回り込みも NG にする。
import os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search
import stage as physics
import stagekit
from stage import World, P
from stagekit import Canvas, staged, finish, each_needed, ways_needed

search.SLOW_MOVES = True      # ゆっくり歩く手でも探す（CLAUDE.md の決まり）

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
MAPS = {}


def stage(name, text, expected, obstacles='', dead_ok=False, each=True, wide=False):
    MAPS[name] = staged(out, MAPS, name, text, expected, obstacles, dead_ok, each, wide)


def needed_each(name, text, want):
    """スイッチを1個ずつ外して解く。want は (x, y) → True（要る）か False（じゃまをするために置いた）。
    同じ向きのスイッチが要るものとじゃまなものの両方にあると、stagekit の obstacles では分けられないので使う。
    x, y は search.drop_each と同じ（左の外枠が x=0、下の外枠が y=0）"""
    notes = []
    ok = True
    for (x, y, c, sol) in search.drop_each(text):
        need = want.get((x, y), True)
        good = (sol is None) if need else (sol is not None)
        if need:
            notes.append('%s(%d,%d) needed' % (c, x, y) if good else '%s(%d,%d) NG (solvable without it)' % (c, x, y))
        else:
            notes.append('%s(%d,%d) in the way' % (c, x, y) if good else '%s(%d,%d) NG (should be solvable without it)' % (c, x, y))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def spiked_needed(name, text, parts):
    """床の高さの足場をトゲに変えて解く。床の高さの足場は、each_needed で外すと下の外枠の上のくぼみになり、足場のまま残る。
    parts は each_needed と同じ形（行と列は外枠を除いた番号）"""
    notes = []
    ok = True
    for label, cells in parts.items():
        g = [list(r) for r in text.split(chr(10))]
        for (r, c0, c1) in cells:
            for c in range(c0, c1 + 1):
                g[r + 1][c + 1] = 'X'
        good = search.search(chr(10).join(''.join(r) for r in g))[0] is None
        ok &= good
        notes.append('%s needed' % label if good else '%s NG (solvable without it)' % label)
    print('    %-58s %s  %s' % (name + ': spike each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def no_zero_g(name, text):
    """たどり着ける全部の状態で、重力の合計がゼロにならないこと（ワールド2の上スイッチの決まり）"""
    zero = [q for (p, a, q) in search.explore(text) if q.gravity() == (0.0, 0.0)]
    ok = not zero
    print('    %-58s %s  %s' % (name + ': no zero-g', 'none' if ok else 'zero-g at (%.1f,%.1f)' % zero[0].pos, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


JUMPS = ('jump', 'jumpwalk', 'sjump', 'diag')
SHAKES = (('switch -0.1', 0.35, 0.4, 0.3, 0.0), ('switch +0.1', 0.55, 0.4, 0.3, 0.0),
          ('body +0.02', 0.45, 0.42, 0.3, 0.0), ('spike +0.15', 0.45, 0.4, 0.45, 0.0),
          ('shift -0.1', 0.45, 0.4, 0.3, -0.1), ('shift +0.1', 0.45, 0.4, 0.3, 0.1))


def replay_path(text):
    """Editor の自動操作がなぞる手順。replay.steps と同じく、トゲを太らせた plain、無ければ search"""
    thin = physics.SPIKE_HALF
    physics.SPIKE_HALF = 0.45
    try:
        return search.plain(text) or search.search(text)[0]
    finally:
        physics.SPIKE_HALF = thin


def robust(text):
    """Editor がなぞる手順が、実機とのずれに強いかを見る。(ok, 短い説明) を返す。
    手順を1手ずつ動かし、頭を打ってから触れたスイッチと、角の回り込みを NG にする。
    次に SHAKES のずれを1つずつ入れて、手ごとに計算の場所から打ち直す（Editor も1.2マス以内なら寄せてから打つ）。
    同じ向きに続けて歩く手は1つにまとめる（Editor は「後の場所を過ぎるまで歩く」）。
    ずらした手で、やられる・ゴールしない・触れるスイッチが変わる・頭を打ってから触れる、のどれかが起きたら NG"""
    sol = replay_path(text)
    if sol is None:
        return False, 'no path'
    base_axis, base_corner = P.axis, P.corner
    hits = []

    def axis(s, dl, g):
        dist = (dl[0] ** 2 + dl[1] ** 2) ** 0.5
        if dist > 1e-6:
            d = (dl[0] / dist, dl[1] / dist)
            r = s.cast(s.pos, d, dist)
            if r and not s.st(r[1], g) and g != (0.0, 0.0) and (r[1][0] * g[0] + r[1][1] * g[1]) > 0.01:
                hits.append(('bonk', s.t))
        return base_axis(s, dl, g)

    def corner(s, d, dist):
        ok = base_corner(s, d, dist)
        if ok:
            hits.append(('corner', s.t))
        return ok

    def move(q, act):
        del hits[:]
        r = search.apply(q, act)
        sw = [(e[2], e[3]) for e in r.log if e[0] == 'switch'] if r is not None else []
        bad = []
        if r is not None and act[0] in JUMPS:
            times = [e[1] for e in r.log if e[0] == 'switch']
            bonks = [t for k, t in hits if k == 'bonk']
            if times and bonks and max(times) > min(bonks):
                bad.append('switch after bonk')
        if any(k == 'corner' for k, t in hits):
            bad.append('corner')
        return r, sw, bad

    saved = (physics.SW_BOX_HALF, physics.HALF, physics.SPIKE_HALF)
    P.axis, P.corner = axis, corner
    notes = []
    try:
        states, results, base_sw, base_bad = [], [], [], []
        q = search.settle(P(World(text)))
        for act in sol:
            states.append(search.clone(q))
            q, sw, bad = move(q, act)
            results.append(q)
            base_sw.append(sw)
            base_bad.append(bad)
            if q is None or q.won:
                break
        if results[-1] is None or not results[-1].won:
            return False, 'path does not win'
        for k, bad in enumerate(base_bad):
            if bad:
                notes.append('%d %s %s' % (k, sol[k][0], '/'.join(bad)))
        segs = []
        for k, act in enumerate(sol[:len(results)]):
            if segs and act[0] in ('walk', 'swalk') and sol[segs[-1][0]] == act and segs[-1][1] == k - 1:
                segs[-1][1] = k
            else:
                segs.append([k, k])
        for label, sw_half, half, spike, shift in SHAKES:
            physics.SW_BOX_HALF, physics.HALF, physics.SPIKE_HALF = sw_half, half, spike
            cur = None
            for k0, k1 in segs:
                act = sol[k0]
                st = states[k0]
                if cur is not None:
                    gap = ((cur.pos[0] - st.pos[0]) ** 2 + (cur.pos[1] - st.pos[1]) ** 2) ** 0.5
                    if gap >= 1.2 or tuple(cur.sec) != tuple(st.sec):
                        st = cur
                q = search.clone(st)
                if half != 0.4:
                    q.pos = (q.pos[0] + q.n[0] * (half - 0.4), q.pos[1] + q.n[1] * (half - 0.4))
                if shift and act[0] in JUMPS:
                    t = (q.n[1], -q.n[0])
                    moved = (q.pos[0] + t[0] * shift, q.pos[1] + t[1] * shift)
                    if q.sup(moved, q.n):      # ふちからはみ出す向きにはずらさない
                        q.pos = moved
                got, flags = [], []
                for k in range(k0, k1 + 1):
                    if q is None or q.won:
                        break
                    q, s2, b2 = move(q, sol[k])
                    got += s2
                    flags += b2
                want = sum((base_sw[k] for k in range(k0, k1 + 1)), [])
                r = results[k1]
                why = ''
                if q is None:
                    why = 'dead'
                elif flags and not base_bad[k0]:
                    why = '/'.join(sorted(set(flags)))
                elif q.won:
                    break
                elif r.won:
                    why = 'no goal'
                elif got != want:
                    why = 'other switches'
                if why:
                    notes.append('%s: %d %s %s' % (label, k0, act[0], why))
                    break
                cur = q
            physics.SW_BOX_HALF, physics.HALF, physics.SPIKE_HALF = saved
    finally:
        physics.SW_BOX_HALF, physics.HALF, physics.SPIKE_HALF = saved
        P.axis, P.corner = base_axis, base_corner
    return not notes, '; '.join(notes[:3]) if notes else 'ok'


def firm(name, count=True):
    """トゲを0.15マス太らせても解けること（margin）と、手順がずれに強いこと（robust）を見る。
    count=False は作者の面。結果を出すだけで、ALL OK には入れない"""
    text = MAPS[name]
    physics.SPIKE_HALF = 0.45
    fat = search.search(text)[0] is not None
    physics.SPIKE_HALF = 0.3
    steady, note = robust(text)
    ok = fat and steady
    tail = ('ok' if ok else 'NG') if count else ('ok' if ok else 'NG (author, not counted)')
    print('    %-58s margin %s, robust %s  %s' % (name + ': firm', 'ok' if fat else 'NG', note, tail))
    if count:
        stagekit.results.append(ok)


def rows(h):
    """Canvas の高さ h の面で、y（下の外枠が0）から行の番号を出す"""
    return lambda y: h - y


def grid(W, H):
    """外枠を含めた座標で組む。左の外枠が x=0、下の外枠が y=0。W, H は外枠を含めた大きさ。
    (Canvas, 1マス置く関数, 四角を埋める関数) を返す"""
    c = Canvas(W - 2, H - 2)

    def at(x, y, ch):
        c.put(H - 2 - y, x - 1, ch)

    def rect(x0, x1, y0, y1, ch='#'):
        for y in range(y0, y1 + 1):
            c.span(H - 2 - y, x0 - 1, x1 - 1, ch)
    return c, at, rect


# 2-1〜2-3 は作者がエディタで直した面（catalog.json の edited）。書き出しでは上書きされない。
# ここの地図は Assets/Maps/World2 の今の中身と同じにしてある。

# ---------------------------------------------------------------- 2-1 右を足す（作者）
# 右スイッチは S の後ろ。右を足して右の壁を歩いて上がる。手前の段は跳び越す。
stage('2-1', '''
######################
#                   G#
#                    #
#                    #
#                    #
#                    #
#                    #
#        ##          #
# >      ##     S    #
######################
''', '>')
firm('2-1', count=False)

# ---------------------------------------------------------------- 2-2 遠くへ跳ぶ（作者）
# 右スイッチは S の後ろ。右を足して走って跳ぶと、6マスのトゲを越えられる。
stage('2-2', '''
########################
#                      #
#                      #
#                      #
#                      #
#                      #
#                      #
# >   S  XXXXXX      G #
########################
''', '>')
firm('2-2', count=False)

# ---------------------------------------------------------------- 2-3 どちらを足すか（作者）
# ゴールは左の壁の上。ゴールへ向かう途中の右スイッチは外れ。要るのは S の後ろの左スイッチ。
stage('2-3', '''
######################
#G                   #
#                    #
#                    #
#                    #
#                    #
#                    #
#                    #
#     >    S    <    #
######################
''', '<', obstacles='>')
firm('2-3', count=False)

# ---------------------------------------------------------------- 2-4 流されて、低く跳んで帰る
# 形: 上を右へ行き、下を左へ戻る。ゴールは S の真下に見えている。
# 気づく: 8マスのトゲは跳んでも越えられない。宙の右スイッチに走って跳びこむと、右へ流されて右の壁に着く。
#         その場で跳んで触れると、横へ進まないまま流されて、8マスのトゲに落ちる。
# 選ぶ: 帰りの下の通路で、どちらへ跳ぶか。右へ跳ぶと天井のトゲに当たり、左へ跳ぶと低く跳べる。
# やる: 4マスの穴を跳んで、宙のスイッチに跳びこみ、右の壁を降りて、下の通路の穴を3つ低く跳んで戻る。
# 上の床の穴は、そのまま下の通路の天井のトゲになる（作者の 1-5 と同じ並べ方）。下の穴は6マスおき。
# 宙のスイッチは、まん中の足場の右の端の上の天井ぎわ。足場の左の端からまん中までなら、どこから走って跳んでも触れて流される。
# 星の案: 下の通路の、右の穴の手前の宙（x=20, y=4）。右の壁に着いたら、歩いて下りずに壁から跳んで下りると取れる。
H = 9
Y = rows(H)
c = Canvas(23, H)
c.span(Y(5), 0, 18)                  # 上の床。右の4マスは下への穴
c.put(Y(6), 1, 'S')
c.span(Y(5), 4, 7, 'X')              # 上の穴1（4マス。ふつうに跳べる）
c.span(Y(5), 11, 18, 'X')            # 上の穴2（8マス。跳んでは越えられない）
c.put(Y(9), 10, '>')                 # 浮いた右スイッチ。まん中の足場の右の端の上の天井ぎわ
c.span(Y(1), 0, 22)                  # 下の床
for x0 in (5, 11, 17):               # 下の穴。上の穴の真下に6マスおき
    c.span(Y(1), x0, x0 + 1, 'X')
c.put(Y(2), 1, 'G')
stage('2-4', c.text(), '>')
each_needed('2-4', MAPS['2-4'], {'middle': [(Y(5), 8, 10)]})
firm('2-4')

# ---------------------------------------------------------------- 2-5 打ち消して、まっすぐ跳ぶ（作者の並びでは 2-4）
# 2026-12-06 に作り直した。作者に「2-4以降が微妙」と言われ、宙のスイッチとトゲの帯をやめて、床のスイッチを歩いて踏む形にした。
# 形: 一画面。右に段、左上にゴールの棚。間はトゲの穴。
# 気づく: 右を足したまま左へ跳ぶと、低く短くしか跳べない。段の上の < で打ち消すと、ふつうの跳びに戻る。
# 選ぶ: 左右どちらのスイッチを踏むか。ゴールは左なので左の < を踏みたくなるが、それは外れ。
# やる: 穴のふちの > を踏み、低く遠くへ跳んで段の面に着いて登る。段の奥の < で打ち消し、左の棚へ跳ぶ。
# 素直な手: 段に登ったまま左へ跳ぶと、トゲの穴に落ちる。打ち消さずに右へ跳ぶと、段の面に立てずに落ちる。
# 初めての打ち消しなので、跳ぶのは2回だけにした。
# 星: 左の棚の下（x=1, y=5）。外れの < を踏むと左の壁を登れて取れる。取ったら < を踏み直して外す。
c, at, rect = grid(20, 12)
rect(1, 5, 1, 1)                     # 左の床
rect(6, 10, 1, 1, 'X')               # トゲの穴
rect(11, 18, 1, 5)                   # 右の段（上 5.5）
rect(1, 7, 7, 7)                     # 左上の棚（上 7.5）
at(1, 8, 'G'); at(1, 2, '<'); at(3, 2, 'S'); at(5, 2, '>'); at(18, 6, '<'); at(1, 5, '*')
stage('2-5', c.text(), '> <', each=False)
needed_each('2-5', MAPS['2-5'], {(1, 2): False})
# 左上の棚は外す確かめに入れない。棚はゴールの足場で、外れの < で左の壁を登らせない仕切りも兼ねる（外すと壁を登って G に着く）
each_needed('2-5', MAPS['2-5'], {'step': [(r, 10, 17) for r in range(5, 10)]})
firm('2-5')

# ---------------------------------------------------------------- 2-6 落ちる前に、流れる向きを決める
# 形: 3階をジグザグに降りる。上の階は右の穴1、中の階はまん中の2マスの穴2から下へ落ちる。
# 気づく: 穴1の真下はトゲ。左へ傾けてから落ちると、ふちを回り込んで左へ流れ、トゲの手前に降りる。
# 選ぶ: 穴2に入る前に、傾きを戻すかどうか。左へ傾けたまま入ると穴の向こうの側面に着き、そこから下りると左へ流れて下の階の左のトゲに落ちる。
# やる: S の後ろの左スイッチを踏み、穴1から落ちて左へ流れる。左へ傾けたまま穴2を渡り、中の階の左の端の右スイッチで傾きを戻す。
#       穴2からまっすぐ落ちて、下の階のトゲを2つ跳び越える。
# スイッチは2つとも壁のつけ根に置いた。歩いて触れるので、跳びの高さで外れることが無い。
# 下の階のトゲは2マス・3マスと広がる。
# 星の案: 穴1の上の宙（x=18, y=7）。上の階の右の側面から跳ぶと、穴1の上へふくらんで取れる。歩いて降りると下を通る。
H = 12
Y = rows(H)
c = Canvas(20, H)
c.span(Y(9), 0, 15)                  # 上の階の床（穴1は x 17..20）
c.put(Y(10), 7, 'S')
c.put(Y(10), 0, '<')                 # 上の階の左の壁のつけ根
c.span(Y(5), 0, 19)                  # 中の階の床
c.span(Y(5), 7, 8, ' ')              # 穴2（x 8..9）
c.span(Y(5), 15, 19, 'X')            # 穴1の真下はトゲ
c.put(Y(6), 0, '>')                  # 中の階の左の壁のつけ根
c.span(Y(1), 0, 6, 'X')              # 下の階の左はトゲ
c.span(Y(1), 10, 11, 'X')            # 下の階のトゲ（2マス・3マス）
c.span(Y(1), 15, 17, 'X')
c.put(Y(2), 18, 'G')
stage('2-6', c.text(), '< >')
firm('2-6')

# ---------------------------------------------------------------- 2-7 二つの塔（作者の並びでは 2-6）
# 2026-12-06 に作り直した。作者に「後半はアクションより考える面」と言われたので、トゲと跳ぶ所を置かない。
# 形: 一画面。左に高い塔（上にゴール）、右に低い塔。間は平らな床。
# 気づく: 打ち消すと、どちらの塔の面にも立てない。右のスイッチをもう一度踏んで外すと、左へ傾く。
# 選ぶ: 低い塔の上で打ち消した後、どうやって左へ傾けるか。
# やる: 右の塔のつけ根の > を踏んで登り、奥の < で打ち消す。塔から降りて > へ戻って踏み直し、左へ傾けて左の塔を登る。
# 素直な手: 打ち消したまま左の塔へ行っても、面に立てない。
# > は右の塔のつけ根。塔から歩いて降りると > より左に着くので、外すには自分で戻る（ゆっくり降りると > の上に着く）。
# S は x=8。x=10 にすると、自動探索の手順が < にちょうど触れた所で歩きを止め、当たりを0.1小さくした確かめで届かない。
# 星: 右上の角（x=20, y=12）。塔の上で < を踏まずに右の壁へ跳び移り、壁を登って取る。取った後も壁を下りれば < を踏める。
c, at, rect = grid(22, 14)
rect(1, 5, 1, 9)                     # 左の塔（上 9.5）
rect(6, 14, 1, 1)                    # 床（塔の間）
rect(15, 20, 1, 5)                   # 右の塔（上 5.5）
at(2, 10, 'G'); at(8, 2, 'S'); at(14, 2, '>'); at(20, 6, '<'); at(20, 12, '*')
stage('2-7', c.text(), '> < >')
firm('2-7')

# ---------------------------------------------------------------- 2-8 上を足すと、床が床でなくなる（作者の並びでは 2-7）
# 2026-12-06 に作り直した。ワールド2で初めて上スイッチを出す。右が入っているときにしか触れない所に置き、無重力にしない。
# 形: 一画面。左に跳び台、右にトゲの穴と右の壁。穴の上に、前の面がトゲの塊が天井から下がっている。
# 気づく: 右が入ったまま上を足すと、重力が真横になる。床が床でなくなり、真横へ落ちて穴を越える。
# 選ぶ: 跳び台の上から跳ぶか、奥の ^ まで歩くか。
# やる: S の後ろの > を踏み、低く遠くへ跳んで跳び台の面に着いて登る。奥の ^ を踏み、塊の下をくぐって右の壁に落ちる。
#       右の壁を歩いて上り、壁から出た段を跳び越えてゴールへ。
# 素直な手: 右を足しただけで跳び台から跳ぶと、塊のトゲに当たる。歩いて降りると穴に落ちる。
# 右を押したまま右の壁に着くと、壁を上へ歩き、壁から出た段に当たって止まる（トゲには向かわない）。
# 星: 右の壁の手前の宙（x=19, y=7）。右の壁に着いた後、壁から真横へ跳んで取る。
c, at, rect = grid(24, 12)
rect(1, 4, 1, 1)                     # 左の床
rect(5, 7, 1, 1, 'X')                # 跳び台の前のトゲ
rect(8, 10, 1, 5)                    # 跳び台（上 5.5）
rect(11, 21, 1, 1, 'X')              # トゲの穴
rect(13, 18, 8, 10)                  # 天井から下がった塊。真横に落ちる線はこの下をくぐる
rect(12, 12, 8, 10, 'X')             # 塊の左の面のトゲ
rect(22, 22, 1, 4, 'X')              # 右の壁の下のトゲ
rect(21, 22, 9, 9)                   # 右の壁から出た段（横の重力では段差になる）
at(1, 2, '>'); at(3, 2, 'S'); at(10, 6, '^'); at(22, 10, 'G'); at(19, 7, '*')
stage('2-8', c.text(), '> ^')
no_zero_g('2-8', MAPS['2-8'])
firm('2-8')

# ---------------------------------------------------------------- 2-9 下りの壁は、跳んで越える
# 形: 縦に深い竪穴を、右の壁を伝って下る。
# 気づく: 右の壁を下りながら跳ぶと、壁から離れて9マスほど下で壁に戻る。上りでは越せないトゲの帯も、下りなら越せる。
# 選ぶ: トゲの帯のどれだけ上から跳ぶか。帯に近すぎても遠すぎても、次の帯に着く。帯3の上では、外れの右スイッチより上で跳ぶ。
# やる: 宙の右スイッチに跳びこんで右の壁に着き、トゲの帯を3回跳び越えて、壁の下のゴールへ。
# トゲの帯は2・4・6マスと長くなり、上の端は9マスおき。帯の間の降りられる所は7マス・5マスと短くなる。
# 道の上の右スイッチは外れ。帯3のすぐ上にあり、下りすぎると触れる。触れると右2つになり、跳びが3マスほどに縮んで6マスの帯を越せない。
# もう一度触れると切れる。帯2を跳んで降りる所からは離した（前は降りた所で触れていた）。
# 星の案: 帯2の横の宙（x=5, y=16）。帯2のすぐ上まで下りてから跳ぶと、跳びの外側で取れる。
#         帯3のすぐ上に降りて外れのスイッチに触れるので、切ってから跳ぶ。
H = 38
Y = rows(H)
c = Canvas(9, H)
c.span(Y(34), 0, 1)                  # S の棚
c.put(Y(35), 1, 'S')
c.put(Y(37), 0, '>')                 # S の後ろの宙の右スイッチ
for top, n in ((27, 2), (18, 4), (9, 6)):
    c.box(Y(top), Y(top - n + 1), 8, 8, 'X')     # 右の壁のトゲの帯
c.put(Y(10), 8, '>')                 # 帯3のすぐ上の右スイッチ（外れ）
c.span(Y(1), 0, 8, 'X')              # 底はトゲ。壁のつけ根だけ床
c.span(Y(1), 8, 8)
c.put(Y(2), 8, 'G')
stage('2-9', c.text(), '>', wide=True, each=False)
needed_each('2-9', MAPS['2-9'], {(1, 37): True, (9, 10): False})
each_needed('2-9', MAPS['2-9'], {'S ledge': [(Y(34), 0, 1)]})
firm('2-9')

# ---------------------------------------------------------------- 2-10 塊のまわりを一周して、ゴールの部屋へ上から入る
# 形: 輪。中の大きな塊のまわりを、下の通路・右の柱・上の通路・左の竪穴の順に一周する。
# 気づく: ゴールは S のすぐ左に見えるが、トゲの壁の向こう。上から回って、左の壁を下りて入るしかない。
# 選ぶ: 上の通路の2つの左スイッチを両方取るか。1つだけでは傾きが消えるだけで、左の壁に立てない。
# やる: 下の通路の穴を2つ跳び、3つめの穴を跳んで柱の前の宙の右スイッチに触れ、柱に着く。柱を登り、低く跳んで塊の上へ。
#       宙の左スイッチを2つ取って左へ傾け、8マスのトゲを跳び越えて左の壁に着き、トゲの帯を跳び越えて壁を下りてゴールへ。
# まとめる考え: 壁を登る（2-1）・遠くへ跳ぶ（2-2）・左右を読む（2-3）・宙のスイッチと低い跳び（2-4）・打ち消す（2-5）・下りの壁で跳ぶ（2-9）。
# 下の通路の穴は3・4マスと広がり、3つめは宙のスイッチで越える。穴の間は3マスでそろえた。
# 柱の前の右スイッチは柱の面のすぐ前。3つめの穴の手前の足場のどこから柱へ走って跳んでも、柱に当たる前後で触れて柱に立てる。
# 左の壁のトゲの帯は、左の壁に着く所のすぐ下。帯を跳び越えて降りた所はゴールより上なので、最後は壁を歩いて下りる。
# 星の案: 左の竪穴の上の宙（x=3, y=18）。左の壁を天井まで登ってから下へ跳ぶと、跳びの外側で取れる。
H = 20
Y = rows(H)
c = Canvas(30, H)
c.span(Y(1), 0, 29)                  # 床
c.box(Y(14), Y(6), 6, 23)            # 中の塊
c.put(Y(2), 8, 'S')
c.box(Y(5), Y(2), 5, 5, 'X')         # ゴールの部屋と下の通路の間のトゲの壁
c.span(Y(1), 11, 13, 'X')            # 下の通路の穴（3マス・4マス）
c.span(Y(1), 17, 20, 'X')
c.span(Y(1), 24, 25, 'X')            # 柱の手前の穴
c.put(Y(4), 25, '>')                 # 柱の左の面のすぐ前の宙の右スイッチ
c.box(Y(14), Y(2), 26, 29)           # 右の柱
c.box(Y(13), Y(7), 24, 24, 'X')      # 塊の右の面のトゲ（柱を登る間）
c.put(Y(17), 21, '<')                # 上の通路の宙の左スイッチ
c.put(Y(17), 18, '<')
c.span(Y(14), 8, 15, 'X')            # 上の通路の8マスのトゲ
c.box(Y(13), Y(12), 0, 0, 'X')       # 左の壁のトゲの帯
c.span(Y(1), 1, 5, 'X')              # ゴールの部屋の床はトゲ
c.put(Y(2), 0, 'G')
stage('2-10', c.text(), '> < <', wide=True)
each_needed('2-10', MAPS['2-10'], {'pillar': [(Y(y), 26, 29) for y in range(2, 15)]})
firm('2-10')

if len(sys.argv) > 2:
    import replay
    replay.export(MAPS, sys.argv[2])
finish()
