import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from w2kit import *
import star_cost

# ---------------------------------------------------------------- 2-10 左を2つ足すと、左の壁が床になる（作者の並びでは 2-9）
# 2026-12-06 に作り直した。前は塊のまわりを走って一周するアクションの面で、作者に「パズル要素がない」と言われた。
# 2026-12-09 の夕方に星を置き直した。作者に「星は面の仕掛けをゴールより難しく使わせるもの」と言われた。
#   前の星は S の穴の宙で、> で穴の壁を登って跳べば取れた。左を2つ足すこととは関係が無かった。
#   ゴールと S を分ける壁を2段低くし、上にトゲを置いた。星はトゲの上の宙へ移した。
# 形: 一画面。ゴールは S のすぐ左だが、トゲをのせた壁の向こう。右の壁・天井・左の壁と部屋をひと回りして入る。
# 無重力にしない: S の穴は右を足さないと出られない。上スイッチは右の壁の高い所だけ。左スイッチは天井の近くだけ。
#   天井から跳んでも、右の壁の上スイッチには届かない高さにした（上が1つ切れると無重力になる）。
# 気づく: 左を1つ足すと、天井が床になるだけ。左の壁は床にならない。
# 選ぶ: 天井から下へ跳んで、宙の2つめの < を取るか。
# やる: > を踏んで穴を出て、右の壁を登りながら ^ を2つ踏む。天井へ回って < を踏み、トゲを跳び越える。
#       宙の < に跳びこんで左上へ傾け、左の壁に着いて下り、ゴールへ。
# 素直な手: 天井を左の角まで歩いても（隅の前のトゲは跳び越せる）、左の壁は下りられない。戻って宙の < を取る。
# 星: トゲをのせた壁の2マス上の宙（x=4, y=7）。左を2つ足して左の壁を下りる途中で、壁を上へ歩きながら跳ぶと取れる。
#     左の壁から跳ぶと、弧は右へ3マスほどふくらんでから左上へ曲がり、天井に着く。
#     低く跳ぶと壁の上のトゲに当たり、高く跳ぶと天井の左の隅の前のトゲ（x=4〜5）に落ちる。取れる高さは約0.8マス（y=6.1〜6.8）。
#     ゴールは壁を歩いて下りるだけで済むが、星は左の壁を床にした跳びの曲がり方まで読ませる。
#     左が1つでは左の壁に立てず、S の穴からはトゲの壁を越せない（切り替えはゴールと同じ。寄り道は約1.3秒）。
# 2026-12-11 に星を直した。作者に「ステージのアイディア自体は面白い。（中略）あと相変わらず星がノーリスク」と言われた。
#   前の星 (4, 6) は、高く跳んでも外れるだけで、やられずに何度でも試せた。星を1段上げ、天井の左の隅の前にトゲを2マス足した。
#   これで、跳ぶのが高すぎても低すぎてもトゲに当たる。天井を左の角まで歩く素直な手は、トゲを跳び越せば今までどおり試せる。
c, at, rect = grid(22, 14)
rect(3, 4, 1, 4)                     # ゴールと S を分ける壁
rect(3, 4, 5, 5, 'X')                # 壁の上のトゲ。左の壁から低く跳ぶと当たる
rect(10, 11, 1, 5)                   # S の穴の右の壁
rect(11, 12, 12, 12, 'X')            # 天井のトゲ
rect(4, 5, 12, 12, 'X')              # 天井の左の隅の前のトゲ。左の壁から高く跳ぶと、弧の終わりがここに落ちる
at(1, 1, 'G'); at(5, 1, 'S'); at(7, 1, '>')
at(20, 4, '^'); at(20, 7, '^')       # 右の壁の上スイッチ
at(15, 12, '<')                      # 天井の左スイッチ。跳ぶ所から離し、右の壁の上から跳んでも届かない所
at(7, 9, '<')                        # 宙の左スイッチ。天井から跳んで取る
at(4, 7, '*')
stage('s2-10', c.text(), '> ^ ^ < <')
star_needs_switch('s2-10')
no_zero_g('s2-10', MAPS['s2-10'])
firm('s2-10')


def star_window(name, text):
    """左を2つ足した重さで左の壁の高さ h から跳び、星に触れて生き残る h があること。
    その h の帯のすぐ下と、すぐ上で跳ぶとやられること（外すとトゲに当たる星）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    bare = text.replace('*', ' ')
    marks = []
    for k in range(10, 116):
        p = P(World(bare)); p.pos = (0.9, k / 10.0); p.gr = True; p.n = (1.0, 0.0); p.v = (0.0, 0.0)
        p.sec = [-1, 2]       # > ^ ^ < < を入れた重さ（左上）
        p.h = -1; p.jq = 0    # 壁を上へ歩きながら跳ぶ
        got = False
        for i in range(200):
            p.step()
            got |= any(stagekit.star_hit(p.pos, c) for c in stars_)
            if p.dead or (p.gr and i > 3):
                break
        marks.append('S' if got and not p.dead else 'x' if p.dead else '.')
    line = ''.join(marks)
    good = [i for i, m in enumerate(line) if m == 'S']
    ok = bool(good) and line[good[0] - 1] == 'x' and line[good[-1] + 1] == 'x'
    note = 'take at y=%.1f..%.1f, dead just below and above' % ((good[0] + 10) / 10.0, (good[-1] + 10) / 10.0) if good else 'no take'
    print('    %-58s %s  %s' % (name + ': star window on the left wall', note, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_gravity(name, text, want):
    """星に触れたときの重力が、いつも want(重力) を満たすこと（やられた手は数えない）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    base_step = P.step
    now, got = [], []

    def step(s):
        base_step(s)
        if any(stagekit.star_hit(s.pos, c, stagekit.STAR_R + 0.05) for c in stars_):
            now.append(s.gravity())
    P.step = step
    try:
        start = search.settle(P(World(text)))
        seen = {search.key(start)}
        queue, head = [start], 0
        while head < len(queue):
            p = queue[head]; head += 1
            for act in search.actions(p):
                del now[:]
                q = search.apply(p, act)
                if q is None:
                    continue
                got.extend(now)
                if q.won:
                    continue
                k = search.key(q)
                if k not in seen:
                    seen.add(k)
                    queue.append(q)
    finally:
        P.step = base_step
    ok = bool(got) and all(want(g) for g in got)
    kinds = sorted(set((round(g[0], 1), round(g[1], 1)) for g in got))
    print('    %-58s %s  %s' % (name + ': star gravity', 'gravity %s' % kinds, 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


def star_firm(name, text):
    """トゲを0.45に太らせても、体を0.42に広げても、星を取ってゴールできること（star_cost.table で見る）"""
    rows_ = text.split(chr(10))
    stars_ = [(x, len(rows_) - 1 - r) for r, line in enumerate(rows_) for x, ch in enumerate(line) if ch == '*']
    saved = (physics.HALF, physics.SPIKE_HALF)
    notes, ok = [], True
    try:
        for label, half, spike in (('base', 0.4, 0.3), ('spike +0.15', 0.4, 0.45), ('body +0.02', 0.42, 0.3)):
            physics.HALF, physics.SPIKE_HALF = half, spike
            best, via, n = star_cost.table(text.replace('*', ' '))
            v = [via.get(c) for c in stars_]
            good = all(x is not None for x in v)
            ok &= good
            notes.append('%s %s' % (label, ' '.join('+%d/+%.1fs' % (x[0] - best[0], x[1] - best[1]) if x else 'cannot' for x in v)))
    finally:
        physics.HALF, physics.SPIKE_HALF = saved
    print('    %-58s %s  %s' % (name + ': star firm', ', '.join(notes), 'ok' if ok else 'NG'))
    stagekit.results.append(ok)


star_gravity('s2-10', MAPS['s2-10'], lambda g: g[0] < 0 and g[1] > 0)
star_window('s2-10', MAPS['s2-10'])
star_firm('s2-10', MAPS['s2-10'])

finish()
