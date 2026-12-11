# 星がゴールより手間のかかる所にあるかを見る確かめ（2026-12-12 にワールド3〜5の星を置き直したときに作った）。
# star_cost.py と同じ数え方で、星に触れてゴールするとスイッチやボタンを何回多く切り替えるかを見る。
import star_cost, stagekit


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


def cleared(text, cells):
    """cells の (x, y) を空けたマップ"""
    rows_ = [list(r) for r in text.split(chr(10))]
    for x, y in cells:
        rows_[len(rows_) - 1 - y][x] = ' '
    return chr(10).join(''.join(r) for r in rows_)
