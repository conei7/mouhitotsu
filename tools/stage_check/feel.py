# 面の手ざわりを数える。解けるかではなく、遊んだときに危なさと判断があるかを見る。
# 使い方: python tools/stage_check/feel.py Assets/Maps/World2/2-4.txt [ほかの面 ...]
#
# 2026-12-04 に、作者が作り直したワールド1と Claude のワールド2〜8を比べて作った。
# 作者のワールド1（1-3〜1-10）の値を目安にする。kill・jumps・auto のどれかが外れたら、その面を見直す。
#   kill   探した手のうち、トゲに当たって終わる手の割合。作者 0.05〜0.36（平均0.18）。Claude のワールド3・4（前の6・7）は0.02以下。
#   jumps  解く手順で跳ぶ回数。作者は全部2回以上。Claude のワールド3（前の6）は10面中8面が1回以下（歩くだけで解ける）。
#   auto   S からゴールの向きへ歩くだけで踏む、要るスイッチやボタン。作者の面には無い。Claude の面は19面にあった。
#   near   解く手順のうち、トゲから1.5マス以内にいる時間の割合。参考に出すだけ。作者の 1-4・1-8・1-10 も 0.05 未満。
#   retry  解く手順で、別の手を選ぶとやられる所のうち最後のものまでの秒数。やられると S からやり直すので、1回の失敗でこれだけ戻される。
#          参考に出すだけ。作者 1.2〜9.8秒（1-7 だけ21.7秒）。後ろに付く秒数は手順全体の長さ。2026-12-07 に足した。
# 数字は自動探索の手順から出したもので、人が遊んだ結果ではない。
# 失敗の無い導入の面（作者の 1-1・1-2 も kill 0）や考える面は kill が低くてもよい。そのときも jumps と auto は守る。
# 詳しくは reports/作者のワールド1と比べて足りないもの.md（手元だけにある）。
import io
import os
import sys
from multiprocessing import Pool

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
LIMIT = 40000
GOOD = {'kill': 0.04, 'jumps': 2}


def feel(path):
    import search
    import stage
    from stage import P, World
    search.SLOW_MOVES = True
    text = io.open(path, encoding='utf-8').read().replace('\r', '').strip('\n')
    rows = text.split('\n')
    H = len(rows)
    w = World(text)
    if w.start is None or w.goal is None:
        return path, None, 'S か G が無い'
    # kill: 状態を広く探し、やられて終わる手を数える
    died = [False]
    orig = search.settle

    def settle(p):
        r = orig(p)
        if r is None:
            died[0] = p.dead
        return r
    search.settle = settle
    start = orig(P(w))
    seen = {search.key(start)}
    states = [start]
    kills = trans = 0
    head = 0
    while head < len(states) and len(states) < LIMIT:
        p = states[head]
        head += 1
        for act in search.actions(p):
            died[0] = False
            q = search.apply(p, act)
            trans += 1
            if q is None:
                kills += died[0]
                continue
            if q.won:
                continue
            k = search.key(q)
            if k not in seen:
                seen.add(k)
                states.append(q)
    search.settle = orig
    # jumps と near: 人に近い手順（歩き1・跳び30で数えていちばん少ない手順）を1コマずつ追う
    human = search.plain(text) or search.search(text)[0]
    if not human:
        return path, None, '解けない'
    spikes = [(c, H - 1 - r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch == 'X']
    poss = []
    step = P.step

    def record(self):
        step(self)
        poss.append(self.pos)
    P.step = record
    q = orig(P(w))
    risky = []
    for act in human:
        # retry: この手の前で、別の手を選ぶとやられるか。やられるなら、ここまでの時間をやり直すことになる
        t0 = q.t
        P.step = step
        search.settle = settle
        for other in search.actions(q):
            died[0] = False
            if other != act and search.apply(q, other) is None and died[0]:
                risky.append(t0)
                break
        search.settle = orig
        P.step = record
        q = search.apply(q, act)
    P.step = step
    retry = max(risky) if risky else 0.0
    total = q.t
    near = sum(1 for x, y in poss if spikes and min(max(abs(x - a), abs(y - b)) for a, b in spikes) <= 1.5) / max(1, len(poss))
    jumps = sum(1 for a in human if a[0] != 'walk')
    # auto: ゴールの向きへ歩くだけで触れたものを外し、解けなくなるなら「要るものが道の上にある」
    p = orig(P(w))
    d = 1 if w.goal[0] > p.pos[0] else -1
    auto = ''
    for _ in range(int(8 / stage.DT)):
        p.h = d
        p.step()
        if any(e[0] in ('switch', 'button') for e in p.log):
            cells = [(c, r) for r, row in enumerate(rows) for c, ch in enumerate(row) if ch in '<>^v0123456789']
            c, r = min(cells, key=lambda cr: abs(cr[0] - p.pos[0]) + abs(H - 1 - cr[1] - p.pos[1]))
            g = [list(x) for x in rows]
            ch = g[r][c]
            g[r][c] = ' '
            sol, _, status = search.search('\n'.join(''.join(x) for x in g))
            if sol is None and status == 'exhausted':
                auto = '%s(%d,%d)' % (ch, c, r)
            break
        if p.dead or p.won:
            break
    return path, dict(kill=kills / max(1, trans), near=near, jumps=jumps, auto=auto, retry=retry, total=total), ''


def main(paths):
    bad = 0
    with Pool(min(len(paths), 12)) as pool:
        for path, m, err in pool.imap(feel, paths):
            name = os.path.splitext(os.path.basename(path))[0]
            if m is None:
                print('%-8s %s' % (name, err))
                bad += 1
                continue
            notes = []
            if m['kill'] < GOOD['kill']:
                notes.append('やられる手がほぼ無い')
            if m['jumps'] < GOOD['jumps']:
                notes.append('歩くだけで解ける')
            if m['auto']:
                notes.append('要る %s を歩くだけで踏む' % m['auto'])
            bad += bool(notes)
            print('%-8s kill=%.2f near=%.2f jumps=%d retry=%4.1fs/%4.1fs  %s' % (name, m['kill'], m['near'], m['jumps'], m['retry'], m['total'], ' / '.join(notes) if notes else 'ok'))
    return bad


if __name__ == '__main__':
    if len(sys.argv) < 2:
        print(__doc__ if __doc__ else '使い方: python tools/stage_check/feel.py 面のファイル ...')
        sys.exit(2)
    sys.exit(1 if main(sys.argv[1:]) else 0)
