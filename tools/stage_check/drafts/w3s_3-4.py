# 星の下書き: 3-4 閉め直す扉（作者の並びでは 3-9）
# 動かし方: PYTHONIOENCODING=utf-8 python tools/stage_check/drafts/w3s_3-4.py
import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w3kit import *
import star_cost


def star_extra(name, text, at_least, want=True):
    """星に触れてゴールするには、ゴールだけより at_least 回以上多くスイッチやボタンを切り替えること（star_cost.py と同じ数え方）。
    want=False は、at_least 回より少なく取れることを見る（足したものが要ることの確かめ）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    best, via, n = star_cost.table(text.replace('*', ' '))
    notes, ok = [], bool(stars_)
    for xy in stars_:
        v = via.get(xy)
        good = v is not None and (v[0] - best[0] >= at_least) == want
        ok &= good
        notes.append('%s +%d switches, +%.1fs' % (xy, v[0] - best[0], v[1] - best[1]) if v else '%s cannot take' % (xy,))
    print('    %-58s %s  %s' % (name + ': star extra switches', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_cannot(name, text):
    """星に触れてゴールする道が無いこと（足した足場が要ることの確かめ）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    best, via, n = star_cost.table(text.replace('*', ' '))
    ok = bool(stars_) and all(xy not in via for xy in stars_)
    print('    %-58s %s  %s' % (name + ': star', 'cannot take' if ok else 'can take', 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


# ---------------------------------------------------------------- 3-4 閉め直す扉
# 2026-12-07 に作り直した。前は「柱のトゲより上をねらって跳び移る」面で、ボタンは面を上れば必ず踏んだ。中身も 3-10 に近かった。
# 形: 下の階を左へ行って戻り、扉を上って上の階を左へ進む。二重の通路。ワールド3でこの面だけ左へ傾ける。
#   S は右下。左スイッチは扉の奥の部屋の宙にあり、ゴールは部屋の屋根の左端。屋根へ上れる面は扉の右の面しか無い。
# 気づく: 扉を開けると通れるが、上る面が無くなる。屋根と同じ高さまで届く右向きの面は、閉じた扉だけ。
# 選ぶ: スイッチを取って戻ったら、開けた扉をもう一度閉めてから上る。
# やる: 右の壁のボタンを跳んで押し、穴を3つ跳んで宙のスイッチに触れる。傾いたまま低い跳びで穴を3つ戻る。
#   壁ぎわから左へ跳ぶとボタンに触れ、閉じた扉の面に着く。扉を上って屋根へ出て、トゲを2回跳び越える。
# 素直な手: 行きに歩いて越せた1マスの穴は、傾いた帰りに歩くと落ちる。帰りの跳びは約3マスで、穴の手前2マスから跳ぶ。
#   傾いたあと近くの左の壁をそのまま上ると、天井のトゲに当たる。扉を閉めても、歩いて近づくと扉のつけ根の穴に落ちる。
#   扉を開けたままだと上る面が無い。扉を消した面と開かない面は解けないことを replaced で見る。
# トゲ: 下の階の床の穴が3つ（1・2・2マス、間は4マス）。部屋の左上の天井に1つ。屋根の上に2マスが2つ（間は10マス）。
# 宙のスイッチに跳んで触れると、床か左の壁（高さ3.8まで）に降りる。どこに降りても戻れる。
# 屋根と扉は上る面とじゃまの役。each_needed にはかけない。
# 星: (32, 7)。右の部屋の右上の隅。ボタンの真上の天井の下。
#   扉の右に、0 で閉じる段 k を足した。ボタンで扉を開けると段が出る。段から右上へ跳ぶと隅の星に届く。
#   星を取ったあとは右の壁ぞいに降りて、ボタンをもう一度押す。扉が閉まり、段も消える。左の部屋へ行くには、もう一度押して扉を開ける。
#   ゴールだけより 0 を2回多く押す（star_cost で +2、寄り道は2.9秒）。段が無いと、この高さへ跳べる足場が無い。
# 2026-12-12 に星を置き直した。作者に星が「ノーリスク」と言われた。
#   前の (25, 6) は、閉め直した扉の面から右へ跳ぶだけで取れた。押す回数はゴールと同じだった。
#   右の部屋に段 k を足し、星を右上の隅へ移した。
H = 13
y = rows(H)
c = Canvas(32, H)
c.span(y(8), 0, 20)                # 部屋の屋根（上の階の床）
c.box(y(7), y(1), 20, 20, 'a')     # 扉。屋根の右端の下
c.put(y(7), 0, 'X')                # 部屋の左上の天井のトゲ
c.put(y(1), 27, 'S')
c.put(y(3), 31, '0')               # 右の壁のボタン。歩くだけでは届かない
c.put(y(4), 5, '<')                # 部屋の宙の左スイッチ
c.span(y(9), 13, 14, 'X')          # 屋根の上のトゲ
c.span(y(9), 3, 4, 'X')
c.put(y(9), 0, 'G')
c.box(y(H), y(8), 23, 31)          # 下の階の天井。屋根より右は使わないので埋める
c.put(y(3), 26, 'k')               # 0 で閉じる段。扉を開けると出る。星のためだけの足場
c.put(y(7), 31, '*')
t = stage('s3-4', pits(c.text(), [9, 14, 15, 21, 22]), '0 < 0', wide=True)
replaced('s3-4', t, {'door always open': [(21, yy, ' ') for yy in range(1, 8)],
                    'door never opens': [(21, yy, '#') for yy in range(1, 8)]})
star_needs('s3-4', t, '0')
star_needs('s3-4 door kept open', t.replace('a', ' '), '0')   # 扉が無くても、0 を押さないと段が出ず星に届かない
star_extra('s3-4', MAPS['s3-4'], 2)
star_cannot('s3-4 without the step', MAPS['s3-4'].replace('k', ' '))   # 段が無ければ星に届かない
finish()
