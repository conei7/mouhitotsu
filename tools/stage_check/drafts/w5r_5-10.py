import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w5kit import *
import stagekit
# ---------------------------------------------------------------- d5-10 < で左の壁へ落ち、窓と同じ高さの > で浮いて跳ぶ（15番め。ファイル 5-10 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「帰りは浮いて、窓の真向かいから跳ぶ」。
#   批評: 道が1本。> ^ < を出てきた順に踏むだけ。前半はワールド2の「右と上で横へ落ちる」と同じ。
#   広い面をやめて一画面にした。横のスイッチは < を先に踏む。左の壁に > が2つあり、どちらで浮くかで跳ぶ高さが決まる。
# 形: 一画面。左の縦長の部屋 L と S のいる細いまん中の部屋 C を、窓が2つある壁で分ける。
#     下の窓は床より1段高い。上の窓の右に、トゲで囲んだ横穴がある。横穴は右の縦穴へつながる。縦穴の底にゴールがある。
#     L の左の壁にはトゲの帯が2本ある。> も2つあり、下の帯の上と上の窓の高さに置く。L の床と天井と右の側はトゲ。
# 気づく: 浮いたままでは L へ入れない（下の窓の向かいはトゲ）。< を踏むと重力が左を向き、壁を床にして窓へ落ちられる。
#         左向きの重力なら L の左の壁が床になり、跳んでトゲの帯を越せる。> を踏むと < と打ち消し合って浮く。
#         浮いた高さからまっすぐ右へ跳ぶので、上の窓と同じ高さで浮かないと横穴へ入れない。
# 選ぶ: L のどちらの > で浮くか。星を取るなら、^ を踏んだ後にどこから跳ぶか。
# やる: ^ で浮き、C の床の < で左向きの重力にする。窓の下の段をゆっくり歩いて出て L へ落ちる。
#       左の壁を跳んでトゲの帯を2本越える。下の > は跳び越し、上の窓の高さの > で浮く。
#       右へ跳んで窓と横穴を抜ける。縦穴の右の壁に着いたら、壁を歩いて下りてゴールへ。
# 素直な手: 下の > で浮く。真横に跳ぶと L の右の側のトゲ。浮いたままでは上へ行けない（もう一度踏んで重力を戻す）。
#           窓の下の段をふつうに歩いて出ると、勢いで窓の上のトゲに当たる。
# トゲ: L の左の壁の帯（2回）。L の床・天井・右の側。窓のふち。C の両側。横穴の上下。
# 星: C の右の列（x=10, y=12）。C の右の側のトゲのすぐ横。
#     ^ で浮いた後に S の場所へ戻り、真上へ跳んで取る。天井から床へ跳び戻る。
#     左へ歩くと ^ をまた踏んで浮かなくなるので、踏み直す。ゴールよりスイッチを2回多く踏む。^ が無いと取れない。

NAME = 'd5-10'


def climb():
    g = Grid(17, 19)
    g.wall(7, (3, 4), (15, 16))           # L と C の間の壁。下の窓と上の窓。窓の下の段 (7, 1..2) は、外すと詰む所ができる
    g.put(7, 5, 'X'); g.put(8, 5, 'X'); g.put(7, 14, 'X'); g.put(7, 17, 'X')   # 窓のふち
    g.fill(6, 6, 5, 14, 'X'); g.put(6, 17, 'X')              # L の右の側（浮いて真横に跳ぶと当たる）
    g.put(1, 17, 'X' * 5); g.put(1, 1, 'X' * 6)              # L の天井と床
    g.put(1, 5, 'X'); g.put(1, 6, 'X'); g.put(1, 11, 'X'); g.put(1, 12, 'X')   # L の左の壁のトゲの帯
    g.put(1, 9, '>')                      # 下の > はおとり（星には使う）
    g.put(1, 16, '>')                     # 上の窓の高さの >
    g.fill(12, 13, 1, 17); g.put(12, 15, '  '); g.put(12, 16, '  '); g.put(12, 14, 'XX'); g.put(12, 17, 'XX')   # 横穴
    g.fill(11, 11, 1, 14, 'X'); g.put(11, 17, 'X')           # C の右の側
    g.fill(8, 8, 6, 14, 'X'); g.put(8, 17, 'X')              # C の左の側（上の窓の近く）
    g.put(8, 1, '<'); g.put(9, 1, '^'); g.put(10, 1, 'S')
    g.put(15, 1, 'G')                     # 縦穴の底
    g.put(10, 12, '*')
    return g


def stage5(name, text, expected):
    """world5.py の stage から「置いたものを1個ずつ外す」を除いたもの。> が要るものとおとりの両方にあるため。
    外す調べは needed_each で行う"""
    MAPS[name] = text = write(out, name, text)
    check(name, text, dead_ok=False, wide=False, margin=True)
    order(name, text, expected)
    clearance(name, text)
    return text


def needed_each(name, text, want):
    """スイッチを1個ずつ外して解く。want は (x, y) → True（要る）か False（おとり。外しても解ける）"""
    notes, ok = [], True
    for (x, y, c, sol) in search.drop_each(text):
        need = want.get((x, y), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s' % (c, x, y, ('needed' if need else 'decoy') if good else 'NG'))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)


def float_height(name, text):
    """届く状態と手を全部調べて、ゴールへ跳ぶ手は、上の > で浮いていて下の > が切れているときだけであることを見る。
    下の > で浮いたまま（または両方を入れたまま）ではゴールへ届かない"""
    wins = [p for (p, a, q) in search.explore(text) if q is not None and q.won]
    bad = [p for p in wins if not p.on.get((1, 16)) or p.on.get((1, 9))]
    ok = bool(wins) and not bad
    print('    %-58s %s  %s' % (name + ': floats at the upper > only', '%d winning moves, %d other' % (len(wins), len(bad)), 'ok' if ok else 'NG'))
    results.append(ok)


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


M = stage5(NAME, climb().text(), '^ < >')
needed_each(NAME, M, {(1, 9): False})
float_height(NAME, M)
works(NAME, M, 'window step', [(7, 1), (7, 2)])
star_needs(NAME, M, {'no ^': [(9, 1, ' ')]})
finish()
