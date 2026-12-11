import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w5kit import *
import stagekit
# ---------------------------------------------------------------- d5-7 上の通路から飛び込んでボタンを押し、下の扉を開ける（12番め。ファイル 5-7 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「通れる面を選んで、上下へ跳び移る」。
#   批評: 道が1本。^ を1回踏んだら、仕切りの穴で通路を入れ替えるだけ。5-10 と 5-5 の繰り返し。
#   広い面をやめて一画面にした。仕切りの穴 K と井戸の扉を、ボタン0の k と a の組にした。片方が開くと、もう片方が閉じる。
# 形: 一画面。上下2本の通路を仕切りで分ける。左下に S の部屋、まん中の下に井戸、右下にゴールの部屋。
#     S の部屋の右の端の上に、上の通路へ出る穴 K がある（k なので初めは開いている）。
#     井戸は仕切りの穴 M の下にあり、M はいつも開いている。
#     井戸の右の列の宙にボタン0が浮いている。井戸の右の壁の下に扉（a、初めは閉じている）があり、ゴールの部屋へ通じる。
#     S の部屋の左の端に ^ があり、その左の隅にもボタン0がある。S の部屋の右の壁は井戸のトゲの壁と兼ねる。
# 気づく: ボタンを押すと K が閉じて扉が開く。S の部屋で押すと扉は開くが、K が閉じて下に閉じこめられる。
#         上の通路から井戸の右の列へまっすぐ飛び込むと、落ちる途中で井戸のボタンを押せる。
# 選ぶ: どこで押すか（S の部屋か、井戸へ飛び込む途中か）。井戸のどちらの列へ飛び込むか。
# やる: S から左へ歩いて ^ を踏み、浮く。K の真下へ戻り、真上へ跳んで上の通路へ。
#       井戸の右の列の真上から飛び込み、宙のボタンを押す。開いた扉を抜け、ゴールの部屋の天井と右の壁を歩いてゴールへ。
# 素直な手: 左へ歩きすぎて、^ の先の隅のボタンまで踏む。扉は開くが K が閉じて上へ出られない（もう一度踏めば戻る）。
#           井戸の左の列へ飛び込むとボタンに触れない。底から真上へ跳び直すと来た線を戻るので、押したボタンをまた押してしまう。
# トゲ: 上の通路の天井（M の左のふちの上）。外すと斜めに跳ぶ近道ができる。M のふちと井戸の両側の壁。
#       井戸の底のまん中（列の境目に降りると当たる）。ゴールの部屋の床。
# 星: S の部屋の上の小部屋（x=2, y=6）。床の a の2マスの上。
#     隅のボタンで a を開け、真上へ跳んで取る。戻ってボタンをもう一度押し、K を開け直してから上へ行く。
#     ゴールよりボタンを2回多く押す。ボタンが無いと取れない。

NAME = 'd5-7'


def wells():
    g = Grid(25, 11)
    g.fill(1, 23, 5, 5)                   # 仕切り
    g.fill(1, 3, 6, 9); g.put(1, 5, 'aa'); g.put(1, 6, '  ')    # 星の小部屋（S の部屋の上）
    g.put(7, 5, 'kk')                     # K: S の部屋から上へ
    g.fill(9, 9, 1, 4, 'X'); g.fill(13, 13, 3, 4, 'X')   # 井戸の両側のトゲ。左は S の部屋の右の壁を兼ねる
    g.put(9, 5, 'X   X')                  # M（いつも開いている）と、ふちのトゲ
    g.put(12, 3, '0')                     # 井戸の右の列の宙に浮くボタン
    g.put(11, 1, 'X')                     # 井戸の底のまん中。列の境目に飛び込むと当たる
    g.put(13, 1, 'a'); g.put(13, 2, 'a')  # 井戸からゴールの部屋への扉
    g.fill(14, 23, 6, 9)                  # ゴールの部屋の上は使わないので埋める
    g.put(9, 9, 'X')                      # 上の通路の天井。斜めに跳ぶ近道をふさぐ
    g.put(16, 1, 'X' * 6)                 # ゴールの部屋の床
    g.put(1, 1, '0'); g.put(2, 1, '^'); g.put(8, 1, 'S')        # 隅のボタンはおとり（星には使う）
    g.put(23, 1, 'G')
    g.put(2, 6, '*')
    return g


def stage5(name, text, expected):
    """world5.py の stage から「置いたものを1個ずつ外す」を除いたもの。ボタン0が要るものとおとりの両方にあるため。
    外す調べは needed_each で行う"""
    MAPS[name] = text = write(out, name, text)
    check(name, text, dead_ok=False, wide=False, margin=True)
    order(name, text, expected)
    clearance(name, text)
    return text


def needed_each(name, text, want):
    """スイッチとボタンを1個ずつ外して解く。want は (x, y) → True（要る）か False（おとり。外しても解ける）"""
    notes, ok = [], True
    for (x, y, c, sol) in search.drop_each(text):
        need = want.get((x, y), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s' % (c, x, y, ('needed' if need else 'decoy') if good else 'NG'))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)


def room(p):
    x, y = p.pos
    if y > 5.5:
        return 'S' if x < 3.5 else 'up'     # 星の小部屋は S の部屋の続き
    if x < 8.5:
        return 'S'
    if x < 13:
        return 'well'
    return 'goal'


def traps(name, text):
    """届く状態と手を全部調べて、素直な手が失敗することを見る。
    1. S の部屋でボタンを押した（K が閉じた）ままでは、上の通路へ出る手が無い。
    2. 井戸の右の列でボタンを押して底に降りた後、上の通路へ跳び戻る手は、必ずボタンをもう一度押して扉を閉める。
    3. ゴールの部屋へ入る手は、いつも井戸から扉を抜ける手（ボタンを押してから入る）"""
    moves = search.explore(text)
    leak = [1 for (p, a, q) in moves if room(p) == 'S' and p.tog.get(0) and room(q) == 'up']
    back = [(p, q) for (p, a, q) in moves if room(p) == 'well' and p.pos[0] > 11.5 and p.tog.get(0) and room(q) == 'up']
    undone = [1 for (p, q) in back if q.tog.get(0)]
    enter = [(p, q) for (p, a, q) in moves if room(p) != 'goal' and (q.won or room(q) == 'goal')]
    other = [1 for (p, q) in enter if room(p) != 'well' or not q.tog.get(0)]
    ok = not leak and back and not undone and enter and not other
    print('    %-58s %s  %s' % (name + ': traps', 'S-room press keeps you below (%d leaks), %d jumps back up all close the door (%d not), '
                                  '%d entries all through the door (%d other)' % (len(leak), len(back), len(undone), len(enter), len(other)),
                                  'ok' if ok else 'NG'))
    results.append(bool(ok))


def works(name, text, label, cells):
    """cells を空けた面を解く。詰む状態が出るか、手順が1秒より多く縮むなら、そのマスは働いている"""
    rows = [list(r) for r in text.strip('\n').split('\n')]
    for x, y in cells:
        rows[len(rows) - 1 - y][x] = ' '
    t = '\n'.join(''.join(r) for r in rows)
    _, dead, _ = search.dead_ends(t)
    human = search.plain(t)
    sec = 0.0
    if human:
        q = search.settle(search.P(search.World(t)))
        for a in human:
            q = search.apply(q, a)
        sec = q.t
    base = stagekit.times[name]
    ok = dead > 0 or (human is not None and sec < base - 1.0)
    print('    %-58s %s  %s' % (name + ': without ' + label, '%.1fs (with it %.1fs), dead ends=%d' % (sec, base, dead), 'ok' if ok else 'NG'))
    results.append(ok)


M = stage5(NAME, wells().text(), '^ 0')
needed_each(NAME, M, {(1, 1): False})
replaced(NAME, M, {'K walled': [(7, 5, '#'), (8, 5, '#')], 'door walled': [(13, 1, '#'), (13, 2, '#')]})
traps(NAME, M)
works(NAME, M, 'ceiling spike', [(9, 9)])
star_needs(NAME, M, {'no button in S room': [(1, 1, ' ')]})
finish()
