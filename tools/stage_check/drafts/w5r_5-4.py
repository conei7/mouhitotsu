# ---------------------------------------------------------------- d5-4 1で筒の口が閉じるので、0の足場の裏から歩いて出る（5番め。ファイル 5-4 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「浮いたまま歩いて出ると、真横へ飛ぶ」。
#   批評は「一本道」「歩いて出る手を3回くり返すだけで、5-1 と同じ」。筒を1本にし、歩いて出る足場をボタンで出させる。
# 形: 一画面（22x14）。右に縦の仕切りがあり、まん中の高さ（y=8）にトゲに挟まれた筒が1本だけ通る。筒の先が G の部屋。
#     左上のすみに、戸 b で閉じた小部屋があり、中の左の壁に0がある。天井に1。
#     0 で出る足場 k は宙の1マス（7, 9）。上の面は筒より1段高く、裏の面がちょうど筒の高さになる。
#     1 で出る足場 l は筒の口の手前の宙（10, 7）。上の面がちょうど筒の高さ。ただし同じ1で筒の口（13, 8）も閉じる。
# 気づく: 筒の高さを真横に飛ぶには、筒の高さの面から歩いて出るしかない。壁から真横に跳べる所はトゲにしてある。
#         1 を押すと小部屋の戸が開くが、筒の口が閉じる。1 で出る足場は上が筒の高さに合っていて、いかにも乗りたくなる。
#         0 の足場は上が合っていない。無重力なら裏にも立てるので、裏から歩いて出れば筒の高さを飛ぶ。
# 選ぶ: 1 をいつ押し、いつ押し直すか。どの足場の、どの面から歩いて出るか。
# やる: 浮いて天井の1を押し、開いた戸から小部屋へ飛び込んで0を押す。1 を押し直して口を開ける（戸と l は消える）。
#       0 の足場の裏に跳んで立ち、右へ歩いて出る。真横に飛んで筒を抜け、右の壁から天井を回って G へ。
# 素直な手: 1 で出た足場の上から歩いて出ると、閉じた口に止まる。口を開けようと1を押すと、乗っていた足場も消える。
#           0 だけ取りに行こうとしても、戸は1でしか開かない。1 を押したまま0の足場から出ても、口は閉じている。
# トゲ: 筒の上下と、口の手前の上。左の壁と仕切りの左の面の、筒やくぼみと同じ高さの所（壁から真横に跳んで筒やくぼみへ入れないように）。
#       G の部屋の右の壁の下（筒から出たら、天井を回って下りる）。
# 星: 左の壁の奥行き2マスのくぼみ（1, 6）。上下はトゲ。真横からしか入れない。
#     入る線は、1 の足場 l の裏（y=6）から左へ歩いて出る線だけ。仕切りの左の面の同じ高さはトゲにした。
#     ゴールの道でも1を押している間はあるが、そのとき l の裏へ回って左へ歩いて出る。右へ出ると仕切りのトゲ、
#     くぼみからの帰りに真横へ跳ぶと、l の下をくぐって仕切りのトゲへ飛ぶ。斜めに跳んで戻る。
#     1 を使わずに入る線は無い（star_needs で見る）。ボタンの回数はゴールと同じ。ゴールの道でも 1 を押している間があるため。
#     代わりに危ない所が増える（star_risk でゴール4、星7）。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w5kit import *


def tunnel_room(ledge=True, star=True):
    g = Grid(22, 14)
    g.fill(14, 17, 1, 12)                 # 仕切り
    g.put(14, 8, '    ')                  # 筒（y=8）
    g.put(14, 9, 'XXXX'); g.put(14, 7, 'XXXX')   # 筒の上下のトゲ
    g.put(18, 1, 'G')
    g.face(20, [2, 3, 4, 5])              # G の部屋の右の壁の下。筒から出たら天井を回る
    g.put(2, 1, '^'); g.put(7, 1, 'S')
    g.fill(1, 4, 10, 10)                  # 小部屋の床
    g.put(4, 11, 'b'); g.put(4, 12, 'b')   # 小部屋の戸（1 で開く）
    g.put(1, 11, '0')                     # 小部屋の中の0。y=12 の高さで飛び込むと触れずに入れる
    g.put(7, 9, 'k')                      # 0 の足場。裏の面が筒の高さ
    g.put(10, 12, '1')                    # 天井の1
    if ledge:
        g.put(10, 7, 'l')                 # 1 の足場（おとり）。上の面が筒の高さ。同じ1で口が閉じる
    g.put(13, 8, 'l')                     # 筒の口。1 で閉じる
    g.put(1, 8, 'X')                      # 左の壁から真横に跳んで筒へ行けないように
    g.put(1, 7, 'XX'); g.put(1, 5, 'XX')  # 星のくぼみの上下
    if star:
        g.put(1, 6, '*')
    g.face(13, [3, 4, 5, 6, 7])           # 仕切りの左の面。くぼみの高さへ真横や浅い角度で跳べないように
    g.put(12, 9, 'X')                     # 口の手前の上。閉じた口の面の高い所に立って浅く跳び、くぼみへ入れないように
    return g


M = stage('d5-4', tunnel_room().text(), '^ 1 0 1')
star_needs('d5-4', M, {'no ledge l': [(10, 7, ' ')]})
replaced('d5-4', M, {'no ledge k': [(7, 9, ' ')]})


def decoy_ledge(name, text):
    """1 の足場 l はおとり。外しても解ける（星のためだけに要る）"""
    rows = [list(r) for r in text.split('\n')]
    rows[len(rows) - 1 - 7][10] = ' '
    t = '\n'.join(''.join(r) for r in rows).replace('*', ' ')
    ok = search.search(t)[0] is not None
    print('    %-58s %s  %s' % (name + ': decoy ledge l', 'solvable without it' if ok else 'NOT solvable without it', 'ok' if ok else 'NG'))
    results.append(ok)


def only_from_k(name, text):
    """筒へ入って右の部屋に着く手は、どれも 0 の足場 k の裏か横から出ている。そのとき 1 は切れていて、0 は入っている。
    ゴールに着くときも 0 だけが入っている（1 は押し直して切ってある）"""
    bad, launches, goals = [], set(), set()
    for (p, a, q) in search.explore(text):
        if q is None:
            continue
        if q.won:
            goals.add(tuple(sorted(k for k, v in q.tog.items() if v)))
        if p.pos[0] < 13.5 and q.pos[0] > 17.5:
            near = abs(p.pos[0] - 7) < 1.3 and abs(p.pos[1] - 9) < 1.3
            launches.add((round(p.pos[0], 1), round(p.pos[1], 1)))
            if not near or q.tog.get(1, False) or not q.tog.get(0, False):
                bad.append((round(p.pos[0], 2), round(p.pos[1], 2), a))
    ok = not bad and goals == {(0,)}
    print('    %-58s %s  %s' % (name + ': into the tube only from ledge k', 'launches %s, goal states %s%s' % (
        sorted(launches)[:4], sorted(goals), ('  bad %s' % bad[:3]) if bad else ''), 'ok' if ok else 'NG'))
    results.append(ok)


def top_of_l_is_shut(name, text):
    """1 の足場 l の上から筒の向きへ歩いて出ると、閉じた口に止まる（やられない・抜けない）"""
    w = World(text)
    p = P(w)
    p.pos = (10.0, 7.9); p.gr = True; p.n = (0, 1); p.sec = [0.0, 1.0]; p.on = {(2, 1): True}; p.lastg = (0.0, 0.0)
    p.tog = {1: True}
    q = p
    while q is not None and q.gr and not q.won and q.pos[0] < 11.5:
        q = search.apply(q, ('walk', 1))
    ok = q is not None and not q.won and q.gr and abs(q.pos[0] - 12.1) < 0.2 and abs(q.pos[1] - 7.9) < 0.3
    print('    %-58s %s  %s' % (name + ': walking off the top of l stops at the shut mouth',
                                 'stands at (%.2f, %.2f)' % q.pos if q is not None else 'died', 'ok' if ok else 'NG'))
    results.append(ok)


decoy_ledge('d5-4', M)
only_from_k('d5-4', M.replace('*', ' '))
top_of_l_is_shut('d5-4', M.replace('*', ' '))
finish()
