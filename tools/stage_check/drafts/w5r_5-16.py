# ---------------------------------------------------------------- d5-16 1つのボタンで低い戸と高い戸が入れ替わるので、押す溝を選ぶ（10番め。ファイル 5-16 の作り直し）
# 2026-12-12 に作り直した。前の面のテーマは「トゲの仕切りの口を、下と上で回り分ける」。
#   批評は「一本道」「上スイッチ1つのあと、見えている低い口と高い口を順にくぐるだけ」「広いだけ」。
#   一画面にした。2つの口を、同じボタン0で逆に開け閉めする戸にした（低い戸 a は初め閉じ、高い戸 k は初め開いている）。
# 形: 一画面（20x13）。トゲの仕切りが2本あり、左から左の溝・まん中の溝・右の溝。
#     左の仕切りの下に低い戸 a、右の仕切りの上に天井まで届く高い戸 k。S はまん中の溝の床。上スイッチは左の溝の床のすみ。
#     0 は2つ。まん中の溝の床の台（高さ2）の右はし（13, 3）と、左の溝の天井（3, 11）。G は右の溝の床。
#     左の溝には、0 を偶数回押したときだけ出る宙の石（a、4, 7）と、トゲで上下をはさんだ奥行き2マスのくぼみ（星）がある。
# 気づく: 高い戸は初めから開いているが、重力があると届かない。浮くための上スイッチは、閉じた低い戸の向こう。
#         0 を押すと低い戸が開くが、高い戸が閉じる。浮いたら天井を歩いて高い戸を抜けられる。
# 選ぶ: 0 をどの溝で押すか。左の溝の0を押すと、低い戸が閉まって左の溝に閉じこめられる。
# やる: 重力のまま台に跳び乗って0を踏み、開いた低い戸をくぐって上スイッチで浮く。まん中の溝へ戻り、
#       天井から台の上へ下りて0を踏み直す。高い戸が開いたら天井へ跳び、天井を歩いて高い戸を抜け、G の上から下りる。
# 素直な手: 開いている高い戸へ重力のまま向かう。届かず、0 を踏むと閉じてしまう。
#           浮いたあと、近くの左の溝の0を押す。高い戸は開くが、低い戸が閉まって左の溝から出られない。
#           浮いたまま床を歩いて台へ戻ると、台の角で天井へ放り出される。台の0は上から下りないと踏めない。
# トゲ: 2本の仕切り（戸のところだけ空く）。右の溝の右の壁の下（壁を歩いて G へ下りられないように）。星のくぼみの上下。
# 星: 左の溝の左の壁のくぼみ（1, 8）。真横の高さ y=8 からしか入れない。
#     その線を出すのは、0 を偶数回押したときだけ出る宙の石だけ。左の溝の0（おとり）を押して閉じこめられ、
#     石の上から左へ歩いて出て取る。もう一度0を押して低い戸を開けて出る。ゴールよりボタンが2回多い。
#     くぼみから真横に跳んで戻ると、石の上を越えて仕切りのトゲへ飛ぶ。斜めに跳んで戻る。
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w5kit import *


def two_doors(decoy=True, stone=True, star=True):
    g = Grid(20, 13)
    g.fill(6, 6, 1, 11, 'X'); g.put(6, 1, 'a'); g.put(6, 2, 'a')       # 左の仕切りと低い戸（初め閉じている）
    g.fill(15, 15, 1, 8, 'X'); g.fill(15, 15, 9, 11, 'k')              # 右の仕切りと高い戸（初め開いている）。戸は天井まで
    g.put(1, 1, '^')
    if decoy:
        g.put(3, 11, '0')                 # 左の溝の0（おとり）。押すと低い戸が閉まる
    if stone:
        g.put(4, 7, 'a')                  # 0 で閉じたときだけ出る石。星のためだけに使う
    g.put(1, 9, 'XX'); g.put(1, 7, 'XX')  # 星のくぼみの上下
    if star:
        g.put(1, 8, '*')
    g.fill(11, 13, 1, 2); g.put(13, 3, '0')   # まん中の溝の台と、その右はしの0。重力なら跳び乗れる。無重力では上から下りないと台に立てない
    g.put(9, 1, 'S')
    g.put(17, 1, 'G')
    g.face(18, [2, 3, 4, 5, 6])           # 右の溝の右の壁の下
    return g


def stage_b(name, text, expected, decoys):
    """world5.py の stage と同じ確かめ方。ただし置いたものを外す調べは場所ごとに行い、decoys の場所はおとり（外しても解ける）と見る"""
    MAPS[name] = text = write(out, name, text)
    check(name, text, dead_ok=False, margin=True)
    order(name, text, expected)
    rows = text.split('\n')
    H = len(rows)
    notes, ok = [], True
    for (x, y, c, sol) in search.drop_each(text.replace('*', ' ')):
        if (x, y) in decoys:
            good = sol is not None
            notes.append('%s(%d,%d) decoy' % (c, x, y) if good else '%s(%d,%d) NG (decoy but needed)' % (c, x, y))
        else:
            good = sol is None
            notes.append('%s(%d,%d) needed' % (c, x, y) if good else '%s(%d,%d) NG (solvable without it)' % (c, x, y))
        ok &= good
    print('    %-58s %s  %s' % (name + ': drop each', ', '.join(notes), 'ok' if ok else 'NG'))
    results.append(ok)
    clearance(name, text)
    return text


M = stage_b('d5-16', two_doors().text(), '0 ^ 0', decoys={(3, 11)})
star_needs('d5-16', M, {'no stone': [(4, 7, ' ')], 'no left button': [(3, 11, ' ')]})


def door_rules(name, text):
    """高い戸を抜けて右の溝に入る手は、どれも浮いているとき。左の溝で低い戸が閉じているあいだ（0 が偶数回）は、
    左の溝から出る手が無い（左の溝の0を押すと閉じこめられる）"""
    gravity_in, escape = [], []
    for (p, a, q) in search.explore(text):
        if q is None:
            continue
        if p.pos[0] < 14.5 and q.pos[0] > 15.5 and tuple(q.sec) != (0.0, 1.0):
            gravity_in.append((round(p.pos[0], 2), round(p.pos[1], 2), a))
        if p.pos[0] < 5.6 and not p.tog.get(0, False) and q.pos[0] > 6.4:
            escape.append((round(p.pos[0], 2), round(p.pos[1], 2), a))
    ok = not gravity_in and not escape
    print('    %-58s %s  %s' % (name + ': high door only afloat, left groove sealed by 0',
                                 'gravity in %s, escapes %s' % (gravity_in[:2], escape[:2]) if not ok else 'ok', 'ok' if ok else 'NG'))
    results.append(ok)


door_rules('d5-16', M.replace('*', ' '))
finish()
