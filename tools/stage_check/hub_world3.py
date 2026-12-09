# ワールド3（重力とボタン）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world3.py Assets/Maps/World3
#
# 部屋の作り（2026-12-09 に作り直した。理由は docs/decisions/2026-12-09-星の役割と余白とマップ部屋.md）
# 作者に「扉の間を横に歩くだけで行ける部屋は意味が無い」と言われた。どの扉からも、歩くだけではほかの扉へ行けない部屋にした。
# 部屋は 42×30 で、一画面を超える。カメラはプレイヤーを追う。
# - 2階建て。どちらの階も、天井から下がった柱で区切ってある。柱の下はあいていて、歩いてくぐれる。
#   扉は柱の横の面にだけ付ける。床から跳んでも届かない高さにした。傾けて跳んで柱の面に乗り、面を歩いて扉の前に立つ。
#   柱は床まで届かないので、傾けても床から柱の面へは歩いて行けない。面から下りると、必ず床へ落ちる。
#   柱の幅（1・2マス）と下の端の高さをそろえない。柱の下の端が高い区画には、宙に浮いた足場を置いた。跳ぶ線が扉ごとに変わる。
#   床に段は付けない。傾けていると、重力の向きと逆の側の段を越えられないため。
# - 下の階（3-1〜3-12）: 行きは右スイッチで右へ進み、柱の左の面の扉に乗る（3-1〜3-6）。扉は右へ行くほど高い。
#   右の端に左スイッチが2つ浮かべてある。右スイッチを入れたまま2つとも踏むと左へ傾く。初めの部屋へ戻らずに向きを変えられる。
#   帰りは柱の右の面の扉を、高くなる順に左へたどる（3-7〜3-12）。
#   3-3 と 3-10 の区画は、両側の柱の下が切り替え壁（k）。開いている間は柱の面が高すぎて乗れない。
#   中のボタンを跳んで押すと壁が閉じ、柱の面が床まで続く。傾けて歩いて登る。
# - 上の階（3-13〜3-19）: 初めの部屋の左の壁を左スイッチで登る。上の階の床は切り替え壁（a）でふさいである。
#   初めの部屋のボタンで開ける。上の階のボタンは、上でやり直したときに開け直すためのもの。
#   上の階は左に傾けたまま右へ進み、柱の右の面の扉に乗る。扉は右へ行くほど高い。
# - 次のワールドへの扉（N）は上の階の右下の角にあり、関所（=）に囲まれている。
# - 何にも使わない所は壁で埋めた。
#
# 部屋で R を押すかやられると、仕掛けは初めに戻る。面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。
import io, os, sys, itertools
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
##########################################
######    ##    #    ##    #    ##   #   #
######    ##    #    ##    #    ##   #   #
######    ##    #    ##    #    ##   #D  #
######    ##    #    ##    #D   ##D  #   #
######    ##    #D   ##D   #    ##   #   #
######D   ##D   #    ##    #    ##   #   #
#    #    ##    #    ##    #    ##   #   #
# 0  #    ##    #    ##    #    ##   #   #
#         ##         ##         ##       #
#                                      ==#
#                                      =N#
#aa#######################################
#  ####    ##    ##    ##    #     ##   ##
#  ####D   ##    ##    ##    #     ##   ##
#  ####    ##D   ##    ##    #     ##   ##
#  ####    ##    ##D   ##    #     ##   ##
#  ####    ##    ##    ##D   #     ##   ##
#  ####    ##    ##    ##    #D    ##   ##
#  ####    ##    ##    ##    #     ##D  ##
#  ####    ##    ##    ##    #    D##  D##
#  ####    ##   D##   D##   D#     ##   ##
#  ####    ##    ##    ##    #     ##   ##
#     #   D##    ##    ##    #     ##   ##
#     #    ##     k    k     #     ##   ##
# 0        ##     k 0  k     #          ##
#   >             k    k             < < #
#             ##  k    k  ##             #
#P S              k    k                 #
##########################################'''.strip()


def _state(q):
    return (frozenset(c for c, v in q.on.items() if v), frozenset(c for c, v in q.tog.items() if v))


def _touching(q, doors):
    return {j for j, (y, x) in enumerate(doors) if abs(q.pos[0] - x) < 0.9 and abs(q.pos[1] - y) < 0.9}


def _walk(p, v, doors):
    """search.apply の歩く1手と同じ。落ちている途中も含めて、触れた扉を全部返す。扉は跳んでいる間も入れる"""
    q = search.clone(p); q.slow = False; q.h = v; seen = set()
    for _ in range(search.WALK_STEPS):
        q.step(); seen |= _touching(q, doors)
        if q.dead: return None, seen
        if not q.gr: break
    q.waited = 0.0
    for _ in range(search.AIR_LIMIT):
        if q.dead: return None, seen
        if q.gr and q.pause <= 1e-9: break
        q.step(); seen |= _touching(q, doors)
    else:
        return None, seen
    return search.cooled(q), seen


def walk_only(path):
    """どの扉の前からも、歩くだけ（跳ばない・スイッチもボタンも踏まない）ではほかの扉に触れないことを確かめる。
    スイッチとボタンの組み合わせを全部試す。その状態で扉の前に立てるときだけ、そこから歩く。
    歩いて落ちる間に触れた扉も数える"""
    lines = search.load(path).splitlines()
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    ok = True
    checked = 0
    for i, d in enumerate(doors):
        w = search.World(hub_doors._from(lines, d))
        sws = sorted(w.sw.items())
        chans = sorted(set(ch for (ch, init) in w.toggle.values()))
        stand = []
        for on in itertools.product([False, True], repeat=len(sws)):
            for tg in itertools.product([False, True], repeat=len(chans)):
                p = search.P(w)
                for (c, kind), v in zip(sws, on):
                    if v:
                        p.on[c] = True; dv = stage.DIRV[kind]; p.sec[0] += dv[0]; p.sec[1] += dv[1]
                for ch, v in zip(chans, tg):
                    if v: p.tog[ch] = True
                p.inside = {c for c in w.sw if abs(p.pos[0] - c[0]) < 0.85 and abs(p.pos[1] - c[1]) < 0.85}
                q = search.settle(p)
                if q is None or abs(q.pos[0] - d[1]) >= 0.9 or abs(q.pos[1] - d[0]) >= 0.9:
                    continue
                name = (''.join(k for (c, k), v in zip(sws, on) if v) or '-') + ''.join('+button' if v else '' for v in tg)
                stand.append(name)
                checked += 1
                s0 = _state(q)
                seen = {search.key(q)}; todo = [q]; hit = set()
                while todo:
                    a = todo.pop()
                    for v in (-1, 1):
                        b, touched = _walk(a, v, doors)
                        if b is None or _state(b) != s0:
                            continue
                        hit |= touched - {i}
                        k = search.key(b)
                        if k not in seen:
                            seen.add(k); todo.append(b)
                if hit:
                    ok = False
                    print('door %2d with %s: WALKS TO door %s' % (i + 1, name, ', '.join(str(j + 1) for j in sorted(hit))))
        print('door %2d at (%d,%d): stands with %s' % (i + 1, d[1], d[0], ' '.join(stand) or 'nothing (only touched in the air)'))
    print('walk only: %s (%d door and switch states)' % ('no door reaches another door' if ok else 'SOME DOORS ARE CONNECTED BY WALKING', checked))
    return ok


def needs_switch(path):
    """重力スイッチを全部外すと、どの扉にも届かないことを確かめる。跳ぶだけで届く扉を作らない"""
    lines = search.load(path).splitlines()
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    ok = True
    for i, d in enumerate(doors):
        rows = []
        for r, line in enumerate(lines):
            y = height - 1 - r
            rows.append(''.join(('G' if (y, x) == d else ' ') if c in 'DNP' else (' ' if c in '<>^v' else c) for x, c in enumerate(line)))
        sol, _, _ = search.search(chr(10).join(rows))
        if sol is not None:
            ok = False
            print('door %2d: REACHABLE WITHOUT A GRAVITY SWITCH' % (i + 1))
    print('without gravity switches: ' + ('no door is reachable' if ok else 'SOME DOORS ARE REACHABLE'))
    return ok


rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows))); print()

ok = True
ok &= hub_doors.gate(path)
print()
opened = hub_doors.opened(path)
ok &= walk_only(opened)
print()
ok &= needs_switch(opened)
print()
ok &= hub_doors.main(opened)
print()
ok &= hub_doors.returns(opened)
print()
ok &= hub_doors.spacing(opened)
print()
ok &= hub_doors.tour(opened)
print()
ok &= hub_doors.remembered(opened)
print()

# 下の階はどちらのスイッチでも届く（片方を外しても、柱の面から区画の向かいへ跳べば届く）
# 3-3・3-10 は切り替え壁の区画なのでボタンが要る。上の階はボタン（床のふた）と左スイッチ（左の壁を登る）が要る
expected = [set()] * 2 + [{'0'}] + [set()] * 6 + [{'0'}] + [set()] * 2 + [{'0', '<'}] * 7
assert HUB.count('D') == len(expected) == 19, (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
