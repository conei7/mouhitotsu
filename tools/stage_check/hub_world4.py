# ワールド4（重力とボタンと箱）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world4.py <書き出す先のフォルダ>
#
# 部屋の作り（2026-12-09 に作り直した。35×29 で一画面を超えるので、カメラはプレイヤーを追う）
# 作者に「扉から扉へ横に歩くだけで行けるのは意味が無い」と言われた。扉はすべて、両側を壁か1マスの出っ張りで囲んだ
# くぼみ（器）に置いた。歩くだけでは、どの扉からもほかの扉へ行けない（walk_only で確かめる）。
# 扉は低い順に面の順で並ぶ。同じ高さは左から。
# - 4-1・4-2: 初めの床の左右にある低い段のくぼみ。床から1回跳んで入る。スイッチは要らない。
# - 4-3〜4-17: 重力スイッチで傾けないと届かない。スイッチは床の左右の隅（壁のつけ根）にあり、隅へ歩いたときだけ踏む。
#   < で左へ傾けると左の段と、まん中の柱の右の面を登れる。> で右へ傾けると右の段と、柱の左の面を登れる。
#   柱の両側に浮いた器が4段ずつある。柱の面を登り、傾いた重力のまま横へ跳んで器に入る。
#   外側の器（4-13〜4-15）は、内側の器からもう一度跳んで入る。
# - 4-18〜4-20 と N（上の階）: 天井の中のトンネルに箱がある。右へ傾けると箱が右のボタン（0）を押し、
#   柱の右の切り替え壁（aa）が開く。箱は端に着くたびにボタンを押すので、左へ戻してから右へ送ると aa は閉じる。
#   右へ傾けたまま aa の右の面を登ると、上の階の右の端（4-20）には着くが、左へは渡れない。
#   左のくぼみ（4-18・4-19）へは、aa を開けてから左へ傾け直し（箱は左へ戻るがボタンは押さない）、柱の右の面を登る。
#   左へ傾けたまま歩くと、出っ張りを越えて左のくぼみへ順に下りる。まっすぐの重力なら跳んで渡る。
#   左の端の穴から下りる。穴の底は一方通行の足場（U）で、上からは抜けられ、下からは登れない。
#   N は穴の向こうの左の端にあり、関所（=）でふさいである。N の前の出っ張りは、N から歩いて穴へ落ちないためのもの。
# 箱はプレイヤーの入れないトンネルの中にあり、傾けるたびに端から端へ動くだけなので、どこにも詰まらない。
# 宙に浮いた重力スイッチは置かない。置くと、そこへ戻れない傾きのまま床へ下りて詰む（no_softlock で見つかった）。
# 箱のある部屋なので、面から戻ると仕掛けは初めに戻る（HubMemory は箱のある部屋を覚えない）。
# no_softlock は、初めの場所とすべての扉から行ける状態を全部集め、どの状態からでも全部の扉・P・N・S へ行けるかを見る。
import io, os, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
###################################
#   =                 #############
#   =                 #############
#   =                 #############
# N #   # D # D # D   #############
#####   ############aa#############
#####   ##B       0#aa#############
#####UUU############aa#############
#              #####              #
#  # D # # D # #####  # D #       #
#  ##### ##### #####  #####       #
#              #####              #
#  # D #       #####       # D #  #
#  ##### # D # #####  # D ######  #
#        ##### #####  #####       #
#              #####              #
#              #####              #
# D #    # D # #####  # D #   # D #
#####    ##### #####  #####   #####
#####          #####          #####
#####          #####          #####
##### D ## D # #####  # D # D #####
############## #####  #############
#########      #####      #########
#########      #####      #########
######### D #  #####  # D #########
#############         #############
#############< P S   >#############
###################################'''.strip()

T0 = time.time()
rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows)))


def lap(name):
    print('[%s done at %.0f s]' % (name, time.time() - T0)); print()


def _cells(lines, chars):
    height = len(lines)
    return [(x, height - 1 - r, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in chars]


def walk_only(path):
    lines = search.load(path).split('\n')
    origins = _cells(lines, 'DPN')
    targets = [(x, y) for (x, y, c) in _cells(lines, 'D')]
    ok = True
    for (ox, oy, oc) in origins:
        w = search.World(hub_doors._from(lines, (oy, ox)))
        start = search.settle(search.P(w))
        if start is None:
            continue
        box0 = list(start.boxes)
        seen = {search.key(start)}
        todo = [start]
        hit = set()
        while todo:
            p = todo.pop()
            for v in (-1, 1):
                q = search.clone(p)
                q.h = v
                good = True
                for f in range(search.AIR_LIMIT):
                    q.step()
                    if q.dead or any(q.on.values()) or any(q.tog.values()) or q.sec != [0.0, 0.0] or \
                            any(abs(a[0] - b[0]) + abs(a[1] - b[1]) > 0.01 for a, b in zip(q.boxes, box0)):
                        good = False
                        break
                    for (dx, dy) in targets:
                        if (dx, dy) != (ox, oy) and abs(q.pos[0] - dx) < 0.9 and abs(q.pos[1] - dy) < 0.9:
                            hit.add((dx, dy))
                    if q.gr and f >= search.WALK_STEPS - 1:
                        break
                if not good or not q.gr:
                    continue
                q.h = 0
                k = search.key(q)
                if k not in seen:
                    seen.add(k)
                    todo.append(q)
        if hit:
            ok = False
            print('from %s at (%d,%d): WALKS TO %s' % (oc, ox, oy, ' '.join('(%d,%d)' % d for d in sorted(hit))))
    print('walking only: ' + ('no door reaches another door' if ok else 'NG'))
    return ok


def no_softlock(path):
    lines = search.load(path).splitlines()
    names, spots = hub_doors._places(lines)
    roots = [search.settle(search.P(search.World(hub_doors._from(lines, s)))) for s in spots]
    roots = [r for r in roots if r is not None]
    index = {}
    states = []
    edges = []
    def add(q):
        k = search.key(q)
        if k not in index:
            index[k] = len(states)
            states.append(q)
            edges.append(set())
        return index[k]
    for r in roots:
        add(r)
    head = 0
    while head < len(states) and len(states) < search.NODE_LIMIT:
        p = states[head]
        for act in search.actions(p):
            q = search.apply(p, act)
            if q is None or q.won:
                continue
            edges[head].add(add(q))
        head += 1
    full = head >= len(states)
    back = [[] for _ in states]
    for i, e in enumerate(edges):
        for j in e:
            back[j].append(i)
    ok = full
    for name, (y, x) in zip(names, spots):
        good = [i for i, q in enumerate(states) if abs(q.pos[0] - x) < 0.9 and abs(q.pos[1] - y) < 0.9]
        mark = set(good)
        todo = list(good)
        while todo:
            j = todo.pop()
            for i in back[j]:
                if i not in mark:
                    mark.add(i)
                    todo.append(i)
        stuck = len(states) - len(mark)
        if stuck:
            ok = False
            q = states[next(i for i in range(len(states)) if i not in mark)]
            print('%-7s cannot be reached from %d states, e.g. at (%.1f,%.1f) switches %s box %s' % (
                name, stuck, q.pos[0], q.pos[1], sorted(c for c, v in q.on.items() if v), q.boxes))
    print('states: %d%s; %s' % (len(states), '' if full else ' (STOPPED AT THE LIMIT)',
                                'every door, P, N and S can be reached from every state' if ok else 'SOFTLOCK'))
    return ok


ok = True
ok &= hub_doors.gate(path); lap('gate')
opened = hub_doors.opened(path)
ok &= walk_only(opened)
a_open = os.path.join(out, 'hub_a_open.txt')
io.open(a_open, 'w', newline=chr(10)).write(search.load(opened).replace('a', ' '))
ok &= walk_only(a_open)
os.remove(a_open); lap('walk only')
ok &= no_softlock(opened); lap('softlock')
ok &= hub_doors.returns(opened); lap('returns')
ok &= hub_doors.spacing(opened); print()
ok &= hub_doors.tour(opened); lap('tour')
ok &= hub_doors.remembered(opened); lap('remembered')
# 4-1〜4-17 は < と > のどちらか一方で足りるので、1種類ずつ外しても届く（スイッチを全部外すと届かないことは下で見る）。
# 上の階は箱にボタンを押させるために > が要る。4-18・4-19 は、左へ渡るために < も要る
expected = [set()] * 17 + [{'0', '<', '>'}, {'0', '<', '>'}, {'0', '>'}]
assert HUB.count('D') == len(expected) == 20, (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected); lap('needs')
ok &= hub_doors.main(opened); lap('main')

# 4-3 から後ろは、重力スイッチを全部外すと届かない。4-1・4-2 は跳ぶだけで届く
lines = search.load(opened).split(chr(10))
height = len(lines)
door_spots = sorted((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D')
for i, (dy, dx) in enumerate(door_spots):
    rows_ = []
    for r, line in enumerate(lines):
        y = height - 1 - r
        rows_.append(''.join(('G' if (y, x) == (dy, dx) else ' ') if c in 'DNP' else (' ' if c in '<>' else c)
                             for x, c in enumerate(line)))
    sol, _, _ = search.search(chr(10).join(rows_))
    good = (sol is not None) == (i < 2)
    ok &= good
    print('door %2d without any gravity switch: %s %s' % (i + 1, 'reachable' if sol else 'not reachable', 'ok' if good else 'NG'))
print()

# 箱が無いと、ボタンを押せず上の階へ行けない
lines = search.load(opened).split(chr(10))
height = len(lines)
top = sorted((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D')[17]
no_box = [list(r.replace('B', ' ')) for r in lines]
for r in no_box:
    for i, c in enumerate(r):
        if c in 'DNP':
            r[i] = ' '
no_box[height - 1 - top[0]][top[1]] = 'G'
sol, _, _ = search.search(chr(10).join(''.join(r) for r in no_box))
print('door 18 without the box: %s' % ('not reachable ok' if sol is None else 'REACHABLE NG'))
ok &= sol is None
os.remove(opened)
print()
print('ALL OK' if ok else 'SOMETHING FAILED')
