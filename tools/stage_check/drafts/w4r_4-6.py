# ---------------------------------------------------------------- d4-6 帰ってくる箱が0を踏むので、扉を先に閉めておく（10番め。ファイル 4-6 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「右スイッチを2回踏むと、箱が帰ってくる」。
#   レビューで「一本道で、> を2回押すだけ」と言われた。呼び戻しは前の面と同じにして、帰り道にボタンを足した。
# 形: 一画面（24x7）。右に S と箱。床の高さが箱の通り道で、右の端はトゲのトンネル。トンネルの奥に < がある。
#     左へ戻る途中に扉 k（開いている）と箱のボタン 0 があり、上はトゲの棒。左の宙にもう1つの 0 がある。
#     G は左の端の宙で、箱に乗らないと届かない。
# 気づく: > を入れると箱はトンネルへ流れ、奥の < に触れて止まる。> を切ると < だけが残り、箱は左へ帰ってくる。
#         帰り道の 0 は扉 k とつながっている。箱が踏むと k が切り替わる。
# 選ぶ: 箱を呼び戻す前に、左の宙の 0 で k を閉めておくか。閉めると箱の道をふさぐように見える。
#       閉めておけば、帰ってきた箱が 0 を踏んで k を開け直す。箱は左の端まで行く。
# やる: > を入れて箱をトンネルへ送る。左の宙の 0 を押して k を閉め、戻って > を切る。
#       箱が左の端まで帰ったら、箱に乗って G へ跳ぶ。
# 素直な手: 前の面と同じに、> を入れてすぐ切る。帰ってきた箱が 0 を踏んで k が閉まり、箱はトゲの棒の下で止まる。
#           詰みではない。左の 0 で k を開けてから > を入れ直して切る。箱は 0 を2回踏んで帰ってくる。
# トゲ: トンネル（3マス）、箱の通路の両わき（2マス）、通路の上の棒（3マス）。
#   棒が無いと、自分で通路に下りて箱の 0 を踏める。左の宙の 0 が要らなくなる（下で確かめる）。
# 星: まん中の上の宙（x=13, y=5）。帰ってくる箱を体で止め、箱に乗って跳ぶと届く。
#     止めた箱では G へ行けないので、箱をもう一度トンネルへ送って呼び戻す。k の開け閉めも数え直しになる。
#     ゴールより切り替えが8回多い。S の上の空きを天井で埋めると、傾けて壁を歩いて星に届くので空けてある。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w4kit import *


def canvas(W, H):
    """外枠を含めた座標で組む。左の外枠が x=0、下の外枠が y=0"""
    cv = stagekit.Canvas(W - 2, H - 2)

    def put(x, y, ch):
        cv.put(H - 2 - y, x - 1, ch)

    def fill(x0, x1, y0, y1, ch='#'):
        for y in range(y0, y1 + 1):
            cv.span(H - 2 - y, x0 - 1, x1 - 1, ch)
    return cv, put, fill


cv, put, fill = canvas(24, 7)
put(1, 5, 'G')                       # 左の端の宙。箱に乗らないと届かない
put(5, 4, '0')                       # 左の宙の 0（自分が押す）。歩くだけでは触れない
fill(9, 11, 2, 2, 'X')               # 箱の通路の上のトゲの棒
put(9, 1, 'k'); put(10, 1, 'X'); put(11, 1, '0'); put(12, 1, 'X')   # 扉 k、箱だけが踏む 0、両わきのトゲ
put(14, 2, '>')                      # 宙の >。跳んで触れる
put(16, 1, 'B'); put(17, 1, 'S')
fill(19, 22, 2, 5)                   # 右の壁
fill(19, 22, 1, 1, 'X'); put(20, 1, '<')   # トゲのトンネルと奥の <。箱だけが入る
put(13, 5, '*')
t = stage('d4-6', cv.text(), '> < 0 > < 0', dead_ok=True, each=False)


def needed_each(name, text, want):
    """スイッチとボタンを1つずつ外して解く。want は (x, y) → True（要る）か False（じゃまをするために置いた）。
    0 が2つあり、要る 0 と箱がじゃまをする 0 を stagekit の obstacles では分けられないので使う（world2.py と同じ）"""
    notes = []
    ok = True
    for (x, y, c, sol) in search.drop_each(text):
        need = want.get((x, y), True)
        good = (sol is None) if need else (sol is not None)
        notes.append('%s(%d,%d) %s' % (c, x, y, ('needed' if need else 'in the way') if good else 'NG'))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def solvable_with(name, text, label, changes):
    """マスを置き換えた面が解けること。置いた物の役目を見せるために使う"""
    rows = [list(r) for r in text.split(chr(10))]
    for x, y, c in changes:
        rows[len(rows) - 1 - y][x] = c
    sol = search.search(chr(10).join(''.join(r) for r in rows))[0]
    print('    %-58s %s  %s' % (name + ': ' + label, search.summarize(sol) if sol else 'unsolvable', 'ok' if sol else 'NG'))
    stagekit.results.append(sol is not None)


def naive_recall(name, text):
    """素直な手（左の 0 を押さずに > を入れて切る）で、箱が扉の前（x=10）に止まる。そこからでもまだ勝てる"""
    moves = search.explore(text)
    back, wins, hit = {}, set(), set()
    for (p, a, q) in moves:
        pk = search.key(p)
        if q.won:
            wins.add(pk)
            continue
        qk = search.key(q)
        back.setdefault(qk, set()).add(pk)
        if any(abs(b[0] - 10) < 0.3 for b in q.boxes):
            hit.add(qk)
    good, stack = set(wins), list(wins)
    while stack:
        k = stack.pop()
        for prev in back.get(k, ()):
            if prev not in good:
                good.add(prev)
                stack.append(prev)
    ok = bool(hit) and bool(hit & good)
    print('    %-58s %s  %s' % (name + ': box stopped at the door', '%d states, %d can still win' % (len(hit), len(hit & good)), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


needed_each('d4-6', t, {(11, 1): False})
star_needs('d4-6', t, {'no box': [(16, 1, ' ')], 'no >': [(14, 2, ' ')]})
solvable_with('d4-6', t, 'no bar, no left 0', [(9, 2, ' '), (10, 2, ' '), (11, 2, ' '), (5, 4, ' ')])
naive_recall('d4-6', t)
finish()
