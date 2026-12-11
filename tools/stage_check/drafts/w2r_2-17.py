# ---------------------------------------------------------------- d2-17 部屋を時計回りに回す
# ファイル 2-17 の作り直し（遊ぶ順で17番め）。2度目の作り直し。
# 前の案（床で入れた > を逆さの天井から切る）は、13番め・15番めと同じ「もう一度触れて切る」考えなので外した。
# 形: 一画面（18x18）。柱（x=6〜11）のまわりを通路が回る。左の通路は幅5。左下は埋めた台で、輪はそこで切れている。
#     G は左の壁の下のほう。柱の左の面の下半分と、右の面の上と下にトゲ。右の壁に棚がある。
# 気づく: 斜めの重力では2つの向きの面に立てる。右下では床と右の壁に立てる。右上では右の壁と天井、左上では天井と左の壁。
#         角の手前で次のスイッチを入れると、部屋を回すように次の面へ歩いて移れる。
# 選ぶ: どちらへ回すか。S の左の < で左へ回すと柱の右の面に立てるが、下のトゲで登れない。右の > から時計回りに回す。
# やる: 跳んで宙の > に触れ、右の壁に着く。壁を登って ^ で右の壁が床になる。跳んで2つめの ^ に触れ、右上へ。
#       右の壁から天井へ歩いて回る。< で真上、もう1つの < で左上。天井から左の壁へ回って下り、G へ。
# 素直な手: G は左に見えるので、S の隣の < で左へ回したくなる。左へ回したままでは G に届かない（下の keep_off）。
# トゲと棚: 柱の右の面の下のトゲは、左へ回して柱を登らせないためのもの。無いと < 1つで解ける（下の guard）。
#     柱の右の面の上のトゲと右の壁の棚は、重力がゼロになる手を防ぐ。無いとゼロの重力に届く（下の guard）。
#     棚は S の重力で右の壁を歩いて登る手も止める。棚の下で跳んで越える。
#     柱の左の面の下のトゲは、右上の重力のまま柱の左の面を下りて G に届く手を防ぐ。無いと天井の < が1つで足りる（下の guard）。
# 星: 柱の左の面の、トゲのすぐ上（x=5, y=10）。柱の左の面に立てるのは右上の重力のときだけ。
#     天井の < を2つとも切って右上のまま左の通路へ行き、面を下りて取る。下りすぎるとトゲ。
#     取ったら天井へ戻り、< を2つ入れ直して左の壁へ回る。ゴールより4回多く切り替える。
#     S の左の < は、ゴールと星のどちらにも要らない。1個ずつ外す調べでは「じゃま」と見る。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2kit import *

c, at, rect = grid(18, 18)
rect(6, 11, 4, 13)                   # 柱
rect(11, 11, 11, 13, 'X')            # 柱の右の面の上のトゲ（左上の重力で柱の右の面を下りさせない）
rect(11, 11, 4, 6, 'X')              # 柱の右の面の下のトゲ（左へ回して柱を登らせない）
rect(6, 6, 4, 9, 'X')                # 柱の左の面の下のトゲ（右上の重力で G へ下りさせない。星のわな）
rect(1, 5, 1, 3)                     # 左下の台。輪はここで切れる
rect(15, 16, 8, 8)                   # 右の壁の棚
at(8, 1, 'S')
at(12, 3, '>')                       # 宙の >。跳んで触れると右の壁へ流れる
at(7, 1, '<')                        # 左へ回す <（じゃま）
at(16, 6, '^'); at(16, 11, '^')      # 右の壁の上スイッチ。棚の下と上
at(11, 16, '<'); at(6, 16, '<')      # 天井の <
at(1, 5, 'G')
at(5, 10, '*')
MAP = c.text()
stage('d2-17', MAP, '> ^ ^ < <', each=False)
needed_each('d2-17', MAPS['d2-17'], {(7, 1): False})
star_needs_switch('d2-17')
no_zero_g('d2-17', MAPS['d2-17'])
firm('d2-17')


def keep_off(name, text, cell):
    """cell のスイッチが入ったままゴールする手が無いことを見る（左へ回したままでは G に届かない）"""
    won = [q for (p, a, q) in search.explore(text) if q.won and q.on.get(cell)]
    ok = not won
    print('    %-58s %s  %s' % (name + ': keep %s on' % (cell,), 'no goal' if ok else 'goal NG', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def guard(name, text, label, cells, ch, drop=None):
    """cells を ch に置き換えた面で、困ることが起きるのを見る。
    drop が無ければ、ゼロの重力に届くこと。drop があれば、そのスイッチを外しても解けること"""
    rows = [list(r) for r in text.strip('\n').split('\n')]
    for (x, y) in cells:
        rows[len(rows) - 1 - y][x] = ch
    if drop is None:
        got = any(q.gravity() == (0.0, 0.0) for (p, a, q) in search.explore('\n'.join(''.join(r) for r in rows)))
        what = 'zero-g'
    else:
        rows[len(rows) - 1 - drop[1]][drop[0]] = ' '
        got = search.search('\n'.join(''.join(r) for r in rows))[0] is not None
        what = 'solvable without (%d,%d)' % drop
    print('    %-58s %s  %s' % (name + ': without ' + label, what if got else 'not ' + what + ' NG', 'ok' if got else 'NG'))
    stagekit.results.append(got)


keep_off('d2-17', MAPS['d2-17'], (7, 1))
guard('d2-17', MAPS['d2-17'], 'low right spikes', [(11, y) for y in range(4, 7)], '#', (12, 3))
guard('d2-17', MAPS['d2-17'], 'high right spikes', [(11, y) for y in range(11, 14)], '#')
guard('d2-17', MAPS['d2-17'], 'shelf', [(15, 8), (16, 8)], ' ')
guard('d2-17', MAPS['d2-17'], 'left spikes', [(6, y) for y in range(4, 10)], '#', (6, 16))
finish()
