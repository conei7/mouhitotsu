# ワールドごとのスクリプトで使う共通の部品。マップを書き出す・解けるかを見る・道すじを再生する
# 結果は results にたまる。スクリプトの最後で finish() を呼ぶと、ALL OK か SOMETHING FAILED を出す
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search
from stage import World, P

stage.SPIKE_HALF = 0.3
results = []


def write(out, name, text):
    text = text.strip('\n')
    rows = text.split('\n')
    assert len(set(len(r) for r in rows)) == 1, (name, [len(r) for r in rows])
    io.open(os.path.join(out, name + '.txt'), 'w', newline='\n').write(text)
    print(text)
    return text


def check(name, text):
    """解けること、詰む状態が無いこと、部屋全体が映る大きさであること"""
    rows = text.split('\n')
    size = len(rows[0]) + len(rows)
    sol, nodes, status = search.search(text)
    total, dead, _ = search.dead_ends(text)
    ok = sol is not None and dead == 0 and size <= 36
    print('%-5s %dx%d (sum %d)  %s  dead ends=%d  %s' % (
        name, len(rows[0]), len(rows), size,
        'SOLVED ' + search.summarize(sol) if sol else 'NOT FOUND (%s)' % status, dead, 'ok' if ok else 'NG'))
    results.append(ok)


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


def finish():
    print()
    print('ALL OK' if all(results) else 'SOMETHING FAILED')
