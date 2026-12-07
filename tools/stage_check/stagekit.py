# ワールドごとのスクリプトで使う共通の部品。マップを書き出す・解けるかを見る・道すじを再生する
# 結果は results にたまる。スクリプトの最後で finish() を呼ぶと、ALL OK か SOMETHING FAILED を出す
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, stars
from stage import World, P

stage.SPIKE_HALF = 0.3
results = []


def edited_files():
    """ブラウザのエディタで手を入れた面のファイル名（Assets/Maps からの場所）。catalog.json の edited が true のもの"""
    import json
    path = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', '..', 'Assets', 'Maps', 'catalog.json')
    if not os.path.isfile(path):
        return set()
    data = json.load(io.open(path, encoding='utf-8'))
    return set(st['file'] for w in data['worlds'] for st in w['stages'] if st.get('edited'))


def write(out, name, text):
    text = text.strip('\n')
    rows = text.split('\n')
    assert len(set(len(r) for r in rows)) == 1, (name, [len(r) for r in rows])
    target = os.path.join(out, name + '.txt')
    rel = os.path.basename(os.path.normpath(out)) + '/' + name + '.txt'
    if rel in edited_files() and os.path.isfile(target):
        # 手で直した面は上書きしない。いまのファイルの中身を確かめる
        kept = io.open(target, encoding='utf-8').read().replace('\r', '').strip('\n')
        print('(%s はエディタで直した面。書き換えずに、いまの中身を確かめる)' % rel)
        print(kept)
        return kept
    if 'Unused' not in os.path.normpath(out):     # 外した面には置かない（名前が今の面と重なる）
        text = stars.put(name, text)
    io.open(os.path.join(out, name + '.txt'), 'w', newline='\n').write(text)
    print(text)
    return text


jumps = {}      # 面の名前 → 歩けば済む所は歩く手順（search.plain）で跳んだ回数
times = {}      # 面の名前 → その手順を止まらずに通したときの秒数。面の長さの目安


def check(name, text, dead_ok=False, wide=False, margin=False):
    """解けること、詰む状態が無いこと、大きさが決まりどおりであること。
    dead_ok は、やり直し（R）で戻る前提の面。詰む状態の数は出すが、あっても通す。
    wide は一画面に入らない広い面。幅と高さの合計が36を超えていること（カメラが追う）を見る。
    margin は、トゲを0.15マス太らせても解けること（踏み切りに余裕があること）も見る"""
    rows = text.split('\n')
    size = len(rows[0]) + len(rows)
    sol, nodes, status = search.search(text)
    total, dead, _ = search.dead_ends(text)
    fits = size > 36 if wide else size <= 36
    ok = sol is not None and (dead == 0 or dead_ok) and fits
    # 歩く手順は、場所を0.25マスに丸めて見分けるせいで見つからないことがある。そのときは手数だけの手順で代える
    human = (search.plain(text) or sol) if sol else None
    count = sum(1 for a in human if a[0] != 'walk') if human else 0
    jumps[name] = count
    seconds = 0.0
    if human:
        q = search.settle(P(World(text)))
        for act in human:
            q = search.apply(q, act)
        seconds = q.t
    times[name] = seconds
    note = ''
    if margin and sol is not None:
        stage.SPIKE_HALF = 0.45
        fat, _, _ = search.search(text)
        stage.SPIKE_HALF = 0.3
        ok &= fat is not None
        note = '  margin ' + ('ok' if fat is not None else 'NG')
    print('%-5s %dx%d (sum %d%s)  %s  jumps=%d  %.1fs  dead ends=%d%s  %s' % (
        name, len(rows[0]), len(rows), size, ', wide' if wide else '',
        ('SOLVED ' + search.summarize(human))[:150] if sol else 'NOT FOUND (%s)' % status, count, seconds, dead, note, 'ok' if ok else 'NG'))
    results.append(ok)
    if '*' in text:
        good, notes = star_notes(text)
        print('    %-58s %s  %s' % (name + ': stars', ', '.join(notes), 'ok' if good else 'NG'))
        results.append(good)


STAR_R = 0.38     # 星の当たりの半径（Assets/Resources/StarPickup.prefab と同じ）


def star_hit(pos, c, r=STAR_R):
    """プレイヤー（四角）が星（円）に触れているか。四角どうしで見ると、角だけかすめた所まで取れたことになる"""
    dx = max(abs(pos[0] - c[0]) - stage.HALF, 0.0)
    dy = max(abs(pos[1] - c[1]) - stage.HALF, 0.0)
    return dx * dx + dy * dy < r * r


def star_notes(text):
    """取らなくてもよい星（*）を全部取ってからゴールできるかを見る。ゲームと同じく、やられずに1回で通すこと。
    探す間だけ、星に触れたことを状態に持たせ、全部に触れるまでゴールを数えない"""
    rows = text.split('\n')
    stars = frozenset((x, len(rows) - 1 - r) for r, line in enumerate(rows) for x, c in enumerate(line) if c == '*')
    base_step, base_key = stage.P.step, search.key

    def step(s):
        base_step(s)
        got = getattr(s, 'got', frozenset())
        now = frozenset(c for c in stars if c not in got and star_hit(s.pos, c))
        if now:
            s.got = got | now
        if s.won and getattr(s, 'got', frozenset()) != stars:
            # ゲームではゴールに触れたら面が終わる。星を取る前にゴールを通り抜ける手は数えない
            s.won = False
            s.dead = True
    stage.P.step = step
    search.key = lambda p: base_key(p) + (getattr(p, 'got', frozenset()),)
    try:
        sol = search.search(text)[0]
    finally:
        stage.P.step, search.key = base_step, base_key
    ok = sol is not None
    return ok, ['%d star%s %s' % (len(stars), '' if len(stars) == 1 else 's', 'ok' if ok else 'NG (cannot take all and reach the goal)')]


def rising(names, least):
    """後ろの面ほど長いかを見る。names の順に、止まらずに通した秒数が least 以上であること"""
    for name, need in zip(names, least):
        ok = times.get(name, 0) >= need
        print('    %-58s %.1fs, jumps=%d (at least %.0fs)  %s' % (name + ': length', times.get(name, 0), jumps.get(name, 0), need, 'ok' if ok else 'NG'))
        results.append(ok)


def order(name, text, expected):
    """自動探索の手順で、スイッチとボタンに触れた順を出す。同じものに続けて触れたぶんは打ち消して数える"""
    sol, _, _ = search.search(text)
    seq = []
    if sol is not None:
        p = search.settle(P(World(text)))
        for act in sol:
            p = search.apply(p, act)
            for e in p.log:
                if e[0] in ('button', 'switch'):
                    c = str(e[2])
                    # 同じ向きのスイッチが2つあるときは、入れた回数だけ並べる。切ったときだけ打ち消す
                    undo = e[0] == 'button' or not e[3]
                    if seq and seq[-1] == c and undo:
                        seq.pop()
                    else:
                        seq.append(c)
    got = ' '.join(seq)
    ok = got == expected
    print('    %-58s %s  %s' % (name + ': touched in order', got, 'ok' if ok else 'NG (expected %s)' % expected))
    results.append(ok)


def needed(name, text, obstacles=''):
    """スイッチとボタンを1個ずつ外す。外しても解けるものがあれば、それは要らない。
    obstacles に入れた文字は、じゃまをするために置いたもの。外すと解けるのが正しい"""
    notes = []
    ok = True
    for (x, y, c, sol) in search.drop_each(text):
        if c in obstacles:
            good = sol is not None
            notes.append('%s in the way' % c if good else '%s NG (should be solvable without it)' % c)
        else:
            good = sol is None
            notes.append('%s needed' % c if good else '%s NG (solvable without it)' % c)
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)


def staged(out, maps, name, text, expected, obstacles='', dead_ok=False, each=True, wide=False):
    """面を書き出して、解けること・詰まないこと・触れる順・置いたものが全部要ることを見る。
    each を False にすると、1個ずつ外す調べを飛ばす。わざと要らないスイッチを置いた面に使う"""
    text = write(out, name, text)
    maps[name] = text
    check(name, text, dead_ok, wide=wide, margin=wide)
    order(name, text, expected)
    if each:
        needed(name, text, obstacles)
    return text


def play(name, text, policy, expect='CLEAR', maxt=30):
    """policy(p) が毎コマ (横の入力, 跳ぶか) を返す。結果が expect と同じかを見る"""
    p = P(World(text))
    while p.t < maxt and not p.dead and not p.won:
        h, jump = policy(p)
        p.h = h
        if jump and p.gr:
            p.jq = 0
        p.step()
    res = 'CLEAR' if p.won else ('DEAD' if p.dead else 'TIMEOUT')
    ok = res == expect
    print('    %-58s %-7s at (%.1f,%.1f)  %s' % (name, res, p.pos[0], p.pos[1], 'ok' if ok else 'NG (expected %s)' % expect))
    results.append(ok)


def window(name, text, lo, hi, good, at_least):
    """S から右へ歩き、x0 を越えたところで1回だけ跳ぶ。着地した場所が good なら成功。
    成功する x0 の幅（マス）を出す。幅が狭いほど、踏み切る場所を選ぶ面になる"""
    hits = []
    x0 = lo
    while x0 <= hi + 1e-9:
        p = P(World(text))
        jumped = False
        landed = None
        for _ in range(1500):
            p.h = 1
            if p.gr and not jumped and p.pos[0] >= x0:
                p.jq = 0; jumped = True
                p.step()
                continue
            was = p.gr
            p.step()
            if p.dead:
                break
            if jumped and p.gr and not was:
                landed = p.pos
                break
        if landed is not None and good(landed):
            hits.append(x0)
        x0 += 0.1
    width = (hits[-1] - hits[0] + 0.1) if hits else 0.0
    ok = width >= at_least - 1e-6
    print('    %-58s %.1f tiles (x0 %s)  %s' % (name, width, ('%.1f..%.1f' % (hits[0], hits[-1])) if hits else '-', 'ok' if ok else 'NG (under %.1f)' % at_least))
    results.append(ok)


right = lambda p: (1, False)
hold_and_jump = lambda p: (1, True)


def jump_once_at(x0):
    state = {'done': False}

    def policy(p):
        if p.gr and not state['done'] and p.pos[0] >= x0:
            state['done'] = True
            return (1, True)
        return (1, False)
    return policy



def follow(text, route, shift=0.0, maxt=60):
    """道すじどおりに動かす。道すじは次の3つを並べたもの。
    (向き, 高さ, x)        その高さの面に立ったら x へ歩いて寄り、着いたらその向きへ跳ぶ。向き 0 は真上
    ('go', 高さ, x)        その高さの面に立ったら x へ歩く。着いたら次へ（跳ばない）
    ('spam', 向き, 高さ)   その高さに立つまで、その向きへ歩きながら着地のたびに跳ぶ
    その高さにいない間は、前の向きのまま歩く（崖から降りるため）"""
    wps, final = route
    p = P(World(text))
    i = 0
    side = 0        # 寄り始めたとき、x のどちら側にいたか
    last = 1        # 最後に歩いた向き
    while p.t < maxt and not p.dead and not p.won:
        if i >= len(wps):
            p.h = final
        elif wps[i][0] == 'spam':
            _, d, level = wps[i]
            p.h = d
            last = d
            if p.gr:
                if abs(p.pos[1] - level) < 0.3:
                    i += 1
                else:
                    p.jq = 0
        elif p.gr:
            kind, level, x = wps[i]
            x += shift
            if abs(p.pos[1] - level) >= 0.3:
                p.h = last
                side = 0
            else:
                now = 1 if p.pos[0] < x else -1
                if side == 0:
                    side = now
                if now != side or abs(p.pos[0] - x) < 0.05:
                    side = 0
                    i += 1
                    if kind == 'go':
                        p.h = 0
                    else:
                        p.h = kind
                        p.jq = 0
                        if kind != 0:
                            last = kind
                else:
                    p.h = now
                    last = now
        p.step()
    return 'CLEAR' if p.won else ('DEAD' if p.dead else 'TIMEOUT'), p


def run_routes(routes, maps, export=None):
    """想定の道すじを、踏み切りを前後に0.15マスずらして通す。export にファイル名を渡すと、Editor の自動操作が読む形で書き出す"""
    print()
    print('--- 想定の道すじ（踏み切りを -0.15 / 0 / +0.15 マスずらす）')
    for name in sorted(routes, key=lambda n: int(n.split('-')[1])):
        outcomes = []
        for shift in (-0.15, 0.0, 0.15):
            res, p = follow(maps[name], routes[name], shift)
            outcomes.append('%s %.1fs' % (res, p.t) if res == 'CLEAR' else '%s at (%.1f,%.1f)' % (res, p.pos[0], p.pos[1]))
        good = all(o.startswith('CLEAR') for o in outcomes)
        print('%-5s %s  %s' % (name, ' | '.join(outcomes), 'ok' if good else 'NG'))
        results.append(good)

    if export:
        lines = []
        for name, (wps, final) in routes.items():
            parts = []
            for wp in wps:
                if wp[0] == 'spam':
                    parts.append('spam,%d,%.2f' % (wp[1], wp[2]))
                elif wp[0] == 'go':
                    parts.append('go,0,%.2f,%.2f' % (wp[1], wp[2]))
                else:
                    parts.append('jump,%d,%.2f,%.2f' % (wp[0], wp[1], wp[2]))
            lines.append(name + ';' + str(final) + ';' + ';'.join(parts))
        io.open(export, 'w', newline=chr(10)).write(chr(10).join(lines) + chr(10))


def expect_unsolvable(name, text):
    """自動探索で解けないことを確かめる。要るものを外したマップに使う"""
    sol, _, _ = search.search(text)
    ok = sol is None
    print('    %-58s %s' % (name + ' (should not be solvable)', 'ok' if ok else 'NG'))
    results.append(ok)


def replaced(name, text, variants):
    """マスを置き換えた面が解けないことを見る。variants は 名前 → [(x, y, 文字)]（外枠を0、y は下から）"""
    rows = text.strip('\n').split('\n')
    notes = []
    ok = True
    for label, cells in variants.items():
        r = [list(row) for row in rows]
        for x, y, c in cells:
            r[len(r) - 1 - y][x] = c
        solved = search.search('\n'.join(''.join(row) for row in r))[0] is not None
        ok &= not solved
        notes.append(label + (' solvable NG' if solved else ' unsolvable'))
    print('    %-58s %s  %s' % (name + ': needed', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)


def each_needed(name, text, parts):
    """足場を1つずつ外す。外しても解けるなら、その足場は要らない。
    parts は「名前 → [(行, 列の初め, 列の終わり), ...]」。行と列は外枠を除いた番号（Canvas と同じ）"""
    notes = []
    ok = True
    for label, cells in parts.items():
        g = [list(r) for r in text.split(chr(10))]
        for (r, c0, c1) in cells:
            for c in range(c0, c1 + 1):
                g[r + 1][c + 1] = ' '
        sol, _, _ = search.search(chr(10).join(''.join(r) for r in g))
        good = sol is None
        ok &= good
        notes.append('%s needed' % label if good else '%s NG (solvable without it)' % label)
    print('    %-58s %s  %s' % (name + ': remove each', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)


def ways_needed(name, text, slow=False, jump=False, walkoff=False):
    """降り方や跳び方を1種類ずつ禁じて探す。True を渡した種類は、禁じると解けなくなること。
    slow はゆっくり歩く・ゆっくり跳ぶ、jump はふつうの跳び、walkoff はふつうに歩いて足場を出ること"""
    base_actions, base_apply = search.actions, search.apply

    def without(kinds):
        search.actions = lambda p: [a for a in base_actions(p) if a[0] not in kinds]
        try:
            return search.search(text)[0] is None
        finally:
            search.actions = base_actions

    def without_walkoff():
        def ap(p, act):
            q = base_apply(p, act)
            if q is not None and act[0] == 'walk' and not q.won and not q.dead and abs(q.pos[1] - p.pos[1]) > 0.5:
                return None
            return q
        search.apply = ap
        try:
            return search.search(text)[0] is None
        finally:
            search.apply = base_apply

    notes = []
    ok = True
    for label, want, got in (('slow', slow, None), ('jump', jump, None), ('walk-off', walkoff, None)):
        if not want:
            continue
        got = without(('swalk', 'sjump')) if label == 'slow' else without(('jump', 'jumpwalk')) if label == 'jump' else without_walkoff()
        ok &= got
        notes.append('%s needed' % label if got else '%s NG (solvable without it)' % label)
    print('    %-58s %s  %s' % (name + ': ways', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)


def branches(name, text, routes, gap=1.0):
    """ゴールへの道が2本以上ある面を見る。routes は「道の名前 → その道をふさぐ置き換え [(x, y, 文字)]」（replaced と同じ書き方）。
    - どの道も、ほかの道を全部ふさいだ面で解けること。そのとき、その道の上のスイッチ・ボタン・箱は1つ外すと解けないこと
    - 全部の道をふさぐと解けないこと
    - 道どうしで、止まらずに通す秒数が gap 秒以上か、跳ぶ回数が2回以上違うこと（似た道が2本あるだけにしない）
    スイッチを1個ずつ外す調べ（needed）は、片方の道だけのスイッチで NG になる。分かれ道の面では stage の each を False にして、これで代える"""
    rows = text.strip(chr(10)).split(chr(10))

    def closed(labels):
        r = [list(row) for row in rows]
        for label in labels:
            for x, y, c in routes[label]:
                r[len(r) - 1 - y][x] = c
        return chr(10).join(''.join(row) for row in r)

    ok = True
    notes = []
    stats = {}
    for label in routes:
        t = closed([k for k in routes if k != label])
        sol = search.search(t)[0]
        if sol is None:
            ok = False
            notes.append('%s alone NOT SOLVABLE' % label)
            continue
        human = search.plain(t) or sol
        q = search.settle(P(World(t)))
        for act in human:
            q = search.apply(q, act)
        jumps = sum(1 for act in human if act[0] != 'walk')
        stats[label] = (q.t, jumps)
        loose = [c for (x, y, c, s2) in search.drop_each(t) if s2 is not None]
        ok &= not loose
        notes.append('%s alone %.1fs jumps=%d%s' % (label, q.t, jumps, ('  not needed: ' + ' '.join(loose)) if loose else ''))
    every = search.search(closed(list(routes)))[0] is None
    ok &= every
    notes.append('all closed ' + ('unsolvable' if every else 'SOLVABLE NG'))
    labels = list(stats)
    for i in range(len(labels)):
        for j in range(i + 1, len(labels)):
            (ta, ja), (tb, jb) = stats[labels[i]], stats[labels[j]]
            differ = abs(ta - tb) >= gap or abs(ja - jb) >= 2
            ok &= differ
            if not differ:
                notes.append('%s and %s too alike' % (labels[i], labels[j]))
    print('    %-58s %s  %s' % (name + ': branches', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)


def finish():
    print()
    print('ALL OK' if all(results) else 'SOMETHING FAILED')


class Canvas:
    """広い面を、行と列の番号で組み立てる。外枠は text() が足す。行は上から、列は左から 0 始まり"""

    def __init__(self, width, height):
        self.w = width
        self.h = height
        self.g = [[' '] * width for _ in range(height)]

    def put(self, row, col, s):
        """row 行の col 列から、文字列 s を右へ置く"""
        for i, c in enumerate(s):
            assert 0 <= row < self.h and 0 <= col + i < self.w, (row, col, s)
            self.g[row][col + i] = c
        return self

    def span(self, row, c0, c1, ch='#'):
        """row 行の c0 列から c1 列までを ch で埋める"""
        return self.put(row, c0, ch * (c1 - c0 + 1))

    def box(self, r0, r1, c0, c1, ch='#'):
        """r0〜r1 行、c0〜c1 列の四角を ch で埋める"""
        for r in range(r0, r1 + 1):
            self.span(r, c0, c1, ch)
        return self

    def text(self):
        edge = '#' * (self.w + 2)
        return chr(10).join([edge] + ['#' + ''.join(r) + '#' for r in self.g] + [edge])
