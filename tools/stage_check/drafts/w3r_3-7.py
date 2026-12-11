# ---------------------------------------------------------------- d3-7 1は奥の壁の切れ目と箱のふたを両方閉じるので、2回押す（16番め。ファイル 3-7 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「左右の壁を両方上らないと、箱のふたが開かない」。
#   批評は「一本道。2つの壁を上ってボタンを2つ押すだけで、押す順も決まっていない」。
#   一画面のまま。箱のふたは2枚ある。上の l は 1 で閉じ、下の a は 0 で開く。右の壁 R の下の5マスも l で、初めは開いている（奥はトゲ）。
#   1 を押すと R が上れるようになるが、ふたも閉じる。0 を押したあと、もう一度 1 を押してふたを開け直す。
# 形: 一画面（20x16）。箱の周りを回る輪。左の壁 L の途中に 1、右の壁 R の途中に 0。R の上は細い縦穴で、てっぺんにもう1つの 1。
#     箱の上は L から跳び移る通路。箱の左の面は > で上れ、通路の床の穴から箱の上へ出られる。床の穴は2マスが2つ、R のつけ根はトゲ。
# 気づく: R の下は開いた戸で、奥はトゲ。0 は R の上のほうにある。1 は R の戸と箱の上のふたを一緒に閉じる。
# 選ぶ: 先にどちらの壁を上るか。0 を押したあと、近い箱の左の面から上へ出るか。傾きを戻して L から上るか。
#       R のてっぺんの 1 を押すか。押すとふたは開くが、R の戸も開いて下りる道が無くなる。
# やる: < を踏んで L を上り、1 を押して跳び降りる。< を切って > を入れる。R を上って 0 を押し、跳び降りる。
#       > を切って < を入れ、L を上る。途中の 1 でふたが開く。2マスの切れ目を跳んで通路へ移り、箱の上の穴へ落ちて G へ。
# 素直な手: 0 のある R を先に上る。R の下の戸が開いていて、奥のトゲに当たる。
#           0 を押したあと、> のまま近い箱の左の面を上って通路へ出る。ふたの l が閉じていて入れない。
#           R のてっぺんの 1 でふたを開ける。R の戸も開くので、壁を下りても跳び降りても戸の奥のトゲか、つけ根のトゲに落ちる。
# トゲ: L の2マスの切れ目。R の戸の奥と、R のつけ根の床。床の2マスの穴が2つ。箱の右の面。
# 星: R の縦穴のてっぺん（x=16, y=14）。おとりの 1 の1つ上。おとりの 1 を、わざと2回押させる。
#     0 を押したあと縦穴を上り、1 を押して星を取る。戸が開いたので、下りる前にもう一度 1 を押して戸を閉じる。
#     0 の上から跳び降りて床へ戻る。押し直す前に下りるとトゲに落ちる。ゴールよりボタンが2回多い。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3kit import *

H = 14
y = rows(H)
c = Canvas(18, H)
c.box(y(14), y(1), 0, 1)             # L の壁
c.box(y(9), y(8), 1, 1, 'X')         # L の切れ目（2マス）
c.put(y(6), 2, '1')                  # L の途中の 1
c.span(y(10), 3, 13)                 # 通路の床（箱の上を含む）
c.put(y(10), 7, ' ')                 # 箱の左の面から通路へ出る穴
c.box(y(9), y(4), 8, 12)             # 箱
c.box(y(9), y(4), 12, 12, 'X')       # 箱の右の面はトゲ
c.box(y(8), y(5), 9, 10, ' ')        # 箱の中の縦穴
c.span(y(10), 9, 10, 'l')            # 上のふた（1 で閉じる）
c.span(y(9), 9, 10, 'a')             # 下のふた（0 で開く）
c.put(y(5), 9, 'G')
c.box(y(14), y(11), 11, 14)          # 通路の右。箱の右の上は使わないので埋める
c.box(y(14), y(1), 16, 17)           # R の壁
c.box(y(5), y(1), 16, 16, 'l')       # R の下の戸（1 で閉じる）
c.box(y(5), y(1), 17, 17, 'X')       # 戸の奥のトゲ
c.put(y(7), 15, '0')
c.put(y(13), 15, '1')                # R のてっぺんの 1（おとり）
c.put(y(14), 15, '*')
c.put(y(1), 3, '<').put(y(1), 14, '>')
c.put(y(1), 9, 'S')
M = stage('d3-7', pits(c.text(), [6, 7, 11, 12, 16, 17]), '< 1 < > 0 > < 1', each=False)
star_needs('d3-7', M, '1')


def needed_each(name, text, want):
    """スイッチとボタンを1個ずつ外して解く。want は (x, y) → True（要る）か False（おとり）。x, y は search.drop_each と同じ"""
    notes = []
    ok = True
    for (x, yy, ch, sol) in search.drop_each(text):
        need = want.get((x, yy), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s' % (ch, x, yy, ('needed' if need else 'decoy') if good else ('NG (solvable without it)' if need else 'NG (should be solvable without it)')))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def find(text, tag0, update, hit):
    """状態に印（tag）を足して全部の状態を調べ、hit(tag, 状態) になる最初の状態を返す（無ければ None）。
    update(tag, 行) は、手の間の log の1行ごとに新しい印を返す。押したボタンのマスは ('pushed', マス) の行で分かる"""
    base = sim.P.push

    def push(s, c, who):
        n = len(s.log)
        base(s, c, who)
        if len(s.log) > n:
            s.log.append(('pushed', c))
    sim.P.push = push
    try:
        start = search.settle(P(World(text)))
        seen = {search.key(start) + (tag0,)}
        queue = [(start, tag0)]
        head = 0
        while head < len(queue) and len(seen) < search.NODE_LIMIT:
            p, tag = queue[head]; head += 1
            for act in search.actions(p):
                q = search.apply(p, act)
                if q is None:
                    continue
                t2 = tag
                for e in q.log:
                    t2 = update(t2, e)
                if hit(t2, q):
                    return q
                if q.won:
                    continue
                k = search.key(q) + (t2,)
                if k not in seen:
                    seen.add(k)
                    queue.append((q, t2))
        assert len(seen) < search.NODE_LIMIT
        return None
    finally:
        sim.P.push = base


def expect(name, label, q, want):
    """find の結果が want（True なら見つかる、False なら見つからない）どおりか"""
    ok = (q is not None) == want
    note = ('found at (%.1f,%.1f)' % q.pos) if q is not None else 'none'
    print('    %-58s %s  %s' % (name + ': ' + label, note, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


TOP1, MID1, ZERO = (16, 13), (3, 6), (16, 7)
needed_each('d3-7', M, {TOP1: False})
# R の戸が開いている間は 0 に届かない。L の 1 より先に 0 を押す手は無い
expect('d3-7', '0 before the 1 on L', find(M, 0, lambda t, e: 1 if e == ('pushed', MID1) else (2 if e == ('pushed', ZERO) and t == 0 else t),
                                         lambda t, q: t == 2), False)
# おとりの 1 は助けにならない。奇数回押したままゴールする手は無い
expect('d3-7', 'win with the top 1 pressed odd times', find(M, 0, lambda t, e: t ^ 1 if e == ('pushed', TOP1) else t,
                                                            lambda t, q: q.won and t == 1), False)
# 0 を押したあと > のまま箱の左の面から通路へ出られる（素直な手）。でも < に触れ直さずにゴールする手は無い
after0 = lambda t, e: 1 if e == ('pushed', ZERO) else (2 if t == 1 and e[0] == 'switch' and e[2] == '<' else t)
expect('d3-7', 'reach the box top by the box face after 0', find(M, 0, after0, lambda t, q: t == 1 and not q.won and q.pos[1] > 10.5 and q.pos[0] < 12), True)
expect('d3-7', 'win without < after the last 0', find(M, 0, after0, lambda t, q: q.won and t == 1), False)
finish()
