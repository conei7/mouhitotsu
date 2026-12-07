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

# ---------------------------------------------------------------- 2-7 跳びすぎる（作者の並びでは 2-6）
# 2026-12-07 に作り直した。前の面は跳ぶ所とトゲが無かった。考えも 2-5 の打ち消しと 3-7 の踏み直しに重なっていた。
# 形: 一画面で横に長い。左の段・島・右の壁が、トゲの穴2つ（4マスと9マス）をはさんで並ぶ。ゴールは右の壁の上。
# 気づく: 右を足した跳びは、いつも10マス飛ぶ。段のふちから跳ぶと、島を越えて次の穴に落ちる。
# 選ぶ: どこから踏み切るか。着きたい所の10マス手前を、島と壁のそれぞれで決める。
# やる: 左の奥の > を踏み、段のまん中から跳んで島に乗る。島の右寄りから跳んで右の壁に着き、登ってゴールへ。
# 素直な手: 傾けずに島へ渡ると、次の9マスの穴を越せない（跳んで段へ戻れる）。傾けてふちから跳ぶと、島を越えてトゲに落ちる。
#           島の左寄りから跳ぶと、壁へ届かずトゲに当たる。
# 踏み切れる所（体のまん中の x。stage.py で測った）
#   段から島へ 3.0〜6.8（段は 0.9〜9.9）。6.9 より右は飛びすぎる。傾けないときは逆で、島に乗るのは 6.9〜9.8。
#   島から壁へ 15.1〜16.8（島は 13.2〜16.8）。壁に着く高さは 2.0〜2.6 で、トゲに当たるのは 1.85 より下。
# ひさし（左上の塊）は足場ではない。壁を背にして右へ跳ぶと、左へふくらむぶんが壁に消されて16マス飛ぶ。
#   ひさしが無いと、壁ぎわの 0.9〜1.2 から跳んだときだけ島の右の端に着いたり越えたりする。
#   ひさしの下（x 2.9 まで）で跳ぶと頭を打ち、段の上に小さく降りる。> はくぼみ（幅2・高さ2）の奥の壁のつけ根。
# S は x=8。x=6 と x=7 では、自動探索の手順が > にちょうど触れた所で歩きを止める。当たりを0.1小さくした確かめで届かなくなる。
# 星: 穴1の上の宙（x=12, y=5）。傾けずに段のふちから島へ跳ぶと通る。取ったら段へ跳んで戻り、それから > を踏む。
#     傾けた跳びは、島に乗れる踏み切りからは通らない。
c, at, rect = grid(27, 9)
rect(1, 9, 1, 1)                     # 左の段
rect(1, 2, 4, 7)                     # ひさし。下は幅2・高さ2のくぼみ
rect(10, 13, 1, 1, 'X')              # 穴1（4マス。傾けなくても跳べる）
rect(14, 16, 1, 1)                   # 島
rect(17, 25, 1, 1, 'X')              # 穴2（9マス。傾けないと越せない）
at(1, 2, '>'); at(8, 2, 'S'); at(25, 7, 'G'); at(12, 5, '*')
stage('2-7', c.text(), '>')
spiked_needed('2-7', MAPS['2-7'], {'island': [(6, 13, 15)]})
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

# ---------------------------------------------------------------- 2-9 流れる途中で上を通ると、斜め上へ曲がる（作者の並びでは 2-8）
# 2026-12-06 に作り直した。前は壁を下りながら跳ぶアクションの面で、作者に「パズル要素がない」と言われた。
# 形: 一画面。左に S の穴と高い床、右に下の谷と右の壁。天井を通って S の真上のゴールへ戻る（半回転）。
# 無重力にしない: S の穴は右を足さないと出られない。右スイッチは穴の中だけなので、穴を出た後は右が必ず入っている。
#   左スイッチは天井にあり、上を2つ足した後でしか届かない。天井から跳んでも右の壁の上スイッチには届かない高さにした。
# 気づく: 高い床の端の ^ を踏むと真横へ流れる。流れる途中で宙の ^ を通ると、上が2つになって斜め上へ曲がる。
# 選ぶ: 宙の ^ に跳びこむか、床の端の ^ から流れて通るか。
# やる: > を踏んで穴の右の壁を登り、高い床の端の ^ へ歩く。流れて宙の ^ を通り、曲がって右の壁の上に着く。
#       壁を登って天井へ回り、< で真上の重力にして、天井のトゲを跳び越えて S の真上のゴールへ。
# 素直な手: 宙の ^ に跳びこむと、上が1つのまま真横へ流れて右の壁のトゲに当たる。床の端の ^ を跳び越すと谷に落ちる。
# 星: 天井のまん中の下（x=12, y=8）。真上の重力の間に、天井から下へ跳んで取る。
c, at, rect = grid(24, 12)
rect(5, 12, 1, 5)                    # 高い床。S の穴の右の壁を兼ねる
rect(13, 21, 1, 1, 'X')              # 下の谷
rect(22, 22, 1, 7, 'X')              # 右の壁のトゲ。曲がった後はこれより上に着く
rect(8, 9, 10, 10, 'X')              # 天井のトゲ
at(1, 1, 'S'); at(3, 1, '>')
at(12, 6, '^')                       # 高い床の端
at(14, 6, '^')                       # 宙の上スイッチ。床の端と同じ高さ
at(19, 10, '<')                      # 天井の左スイッチ
at(2, 10, 'G'); at(12, 8, '*')
stage('2-9', c.text(), '> ^ ^ <')
no_zero_g('2-9', MAPS['2-9'])
firm('2-9')

# ---------------------------------------------------------------- 2-10 左を2つ足すと、左の壁が床になる（作者の並びでは 2-9）
# 2026-12-06 に作り直した。前は塊のまわりを走って一周するアクションの面で、作者に「パズル要素がない」と言われた。
# 形: 一画面。ゴールは S のすぐ左だが、高い壁の向こう。右の壁・天井・左の壁と部屋をひと回りして入る。
# 無重力にしない: S の穴は右を足さないと出られない。上スイッチは右の壁の高い所だけ。左スイッチは天井の近くだけ。
#   天井から跳んでも、右の壁の上スイッチには届かない高さにした（上が1つ切れると無重力になる）。
# 気づく: 左を1つ足すと、天井が床になるだけ。左の壁は床にならない。
# 選ぶ: 天井から下へ跳んで、宙の2つめの < を取るか。
# やる: > を踏んで穴を出て、右の壁を登りながら ^ を2つ踏む。天井へ回って < を踏み、トゲを跳び越える。
#       宙の < に跳びこんで左上へ傾け、左の壁に着いて下り、ゴールへ。
# 素直な手: 天井を左の角まで歩いても、左の壁は下りられない。戻って宙の < を取る。
# 星: 左上の角（x=1, y=12）。左の壁に着いた後、ゴールと逆の上へ歩いて取る。
c, at, rect = grid(22, 14)
rect(3, 4, 1, 6)                     # ゴールと S を分ける壁
rect(10, 11, 1, 5)                   # S の穴の右の壁
rect(11, 12, 12, 12, 'X')            # 天井のトゲ
at(1, 1, 'G'); at(6, 1, 'S'); at(8, 1, '>')
at(20, 4, '^'); at(20, 7, '^')       # 右の壁の上スイッチ
at(15, 12, '<')                      # 天井の左スイッチ。跳ぶ所から離し、右の壁の上から跳んでも届かない所
at(7, 9, '<')                        # 宙の左スイッチ。天井から跳んで取る
at(1, 12, '*')
stage('2-10', c.text(), '> ^ ^ < <')
no_zero_g('2-10', MAPS['2-10'])
firm('2-10')

# ---------------------------------------------------------------- 2-11 壁の下り窓
# 2026-12-07 に足した。Astra が作った候補 a2-12（docs/design/面の候補.md）。
# 形 壁の下り窓
# 気づく 壁を歩くと触れるトゲの帯は、帯より高い所から外へ跳ぶとまとめて越せる。
# 選ぶ 着ける高さの範囲から下向きの跳びを始める地点を選ぶ。
# やる 右壁の上部へ渡り、壁から離れる跳びで二つの危険帯の間へ着く。
# 素直な手 下から壁を登ると張り出したトゲに道をふさがれる。
# 星 (31, 26)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
c = Canvas(31, 31)
c.put(7, 0, '>   S                  XX')
c.put(8, 0, '#####XX######')
c.put(13, 0, '                  X')
c.put(14, 0, '                  X')
c.put(15, 0, '                  X')
c.put(16, 0, '                  X           X')
c.put(17, 0, '                  X')
c.put(18, 0, '                  X')
c.put(19, 0, '                  X')
c.put(20, 0, '                  X')
c.put(21, 0, '                  X')
c.put(22, 0, '                  X')
c.put(23, 0, '                  X           X')
c.put(24, 0, '                  X')
c.put(25, 0, '                  X')
c.put(26, 0, '                  X')
c.put(27, 0, '                  X')
c.put(28, 0, '                  X')
c.put(29, 0, '                  X           G')
c.put(30, 0, 'XXXXXXXXXXXXXXXXXXXXXXXXXXXXXXX')
stage('2-11', c.text(), '>', wide=True)
firm('2-11')


# ---------------------------------------------------------------- 2-12 往復の低い廊下
# 2026-12-07 に足した。Astra が作った候補 a2-11（docs/design/面の候補.md）。
# 形 往復の低い廊下
# 気づく 同じ裂け目でも行きの跳びと帰りの跳びで必要な助走が入れ替わる。
# 選ぶ 行きは手前から普通に跳び、帰りは右への長い弧を屋根の手前から使う。
# やる 左端へ取りに行った右重力を保って通路を渡り直し、出口の壁を上る。
# 素直な手 最初から出口の壁に跳んでも上のゴールに届かない。
# 星 (28, 3)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
c = Canvas(28, 9)
c.put(1, 0, '                           G')
c.put(2, 0, '        XXXX')
c.put(3, 0, '                 XXX')
c.put(7, 0, '>                   S')
c.put(8, 0, '######XXX####XXX############')
stage('2-12', c.text(), '>', wide=True)
firm('2-12')


# ---------------------------------------------------------------- 2-13 横穴
# 2026-12-07 に足した。Astra が作った候補 a2-01（docs/design/面の候補.md）。
# 形 横穴
# 気づく 天井をよけるために下向きの重力を足す。
# 選ぶ 二つの溝を越す低い弧を選ぶ。
# やる 後ろの下を踏み、床の切れ目より手前から跳ぶ。
# 素直な手 普通の歩き跳びでは頭が天井のトゲに触れる。
# 星 (27, 2)。本線を外れて取りに行く。
from stagekit import Canvas, each_needed
c = Canvas(27, 6)
c.put(1, 0, '      XXXXXXXXXXXXXXXX')
c.put(4, 0, 'v  S                    G')
c.put(5, 0, '########XX######XX#########')
stage('2-13', c.text(), 'v', wide=True)
firm('2-13')


if len(sys.argv) > 2:
    import replay
    replay.export(MAPS, sys.argv[2])
finish()
