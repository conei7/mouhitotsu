# ワールド2（重力）のマップ部屋を書き出し、扉に届くこと・要るもの・戻れること・文字が重ならないことを確かめる
# 使い方: python tools/stage_check/hub_world2.py Assets/Maps/World2
#
# 部屋の作り（2026-12-09 に作り直した）
# 作者に「2-1 と 2-2 の扉が同じ足場にあり、横に歩くだけで行ける。意味が無い」と言われた。
# どの扉からも歩くだけではほかの扉へ行けない。扉を3つの区切りに分け、区切りごとにスイッチの使い方を変える。
# 部屋は 48×58 で、一画面に収めない。カメラがプレイヤーを追う。
# - 下の広間: 初めの場所（S）と前のワールドへの扉（P）がある。P は高さ1の縁で囲み、跳んで入る。
#   左右の角に重力スイッチがある。左の角の < で左の壁を登れる。右の角の > で右の壁を登れる。
#   壁を歩いて降りると角のスイッチに触れ、重力は元に戻る。
# - 塔（2-1〜2-6）: 広間の上を柱で左右の縦穴に分ける。柱に棚が付き、扉は棚の上にある。
#   左の棚は < で左の壁を登って入る。右の棚は > で右の壁を登って入る。棚の高さで棚の側へ跳ぶ。
# - 右の島（2-7〜2-9）: > で塔の右の縦穴を登りきり、壁の上から右へ跳ぶ。
#   島は8マスおきにあり、右に傾けたときだけ届く。下の床に落ちたら左の端の穴から広間の右上へ戻る。
# - 右の壁の穴（2-10〜2-19）: > で島の下の床から部屋の右の壁を登り、左の穴へ跳んで入る。
# - 次のワールドへの扉（N）は右の壁のいちばん上の穴にある。関所（=）が壁をふさぎ、面を半分クリアすると消える。
#
# 歩くだけで行けないことを守る形
# - 広間は高さ5マス。どの重力でも、広間の床から跳んで縦穴の棚や壁に届かない。
#   低いと右に傾けたまま左の縦穴に跳び込み、棚の横の面に立ててしまう。右に傾いた左の縦穴では、上の棚から歩いて落ちると下の棚に入る。
# - 角のスイッチは縦穴の入口にある。右に傾いたまま左の縦穴に入ろうとすると < に触れ、重力は下向きに戻る。
# - 棚は柱に付け、壁との間を1マスあける。左に傾くと柱の面に立てないので、棚から歩いて出ると壁に降りる。
#
# 部屋で R を押すかやられると、重力は初めに戻る。面から戻ると、入る前の仕掛けの状態のままその面の扉の前に立つ（HubMemory.cs）。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
################################################
###########################################   =#
########################################### N =#
##############################################=#
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
###########################################    #
###########################################D   #
############################################## #
##########                                     #
##########                                     #
##########                                     #
##########            D          D          D  #
########## ##        ###        ###        ### #
########## ##                                  #
#    ##  D ##                                  #
#    ##### ##                                  #
# D  ##    ##                                  #
# #####    ##                                  #
#    ##  D ## ##################################
#    ##### ## ##################################
# D  ##    ## ##################################
# #####    ## ##################################
#    ##  D ## ##################################
#    ##### ## ##################################
# D  ##### ## ##################################
# ########    ##################################
#          #####################################
#          #####################################
#          #####################################
#          #####################################
#< S # P #>#####################################
################################################
'''.strip()


def _spots(lines):
    """面の扉（D）と前後のワールドへの扉（P・N）。名前と (y, x)"""
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    links = sorted(((height - 1 - r, x, c) for r, line in enumerate(lines) for x, c in enumerate(line) if c in 'NP'))
    names = ['door %d' % (i + 1) for i in range(len(doors))] + [c for (_, _, c) in links]
    return names, doors + [(y, x) for (y, x, _) in links]


def _near(q, spot):
    return abs(q.pos[0] - spot[1]) < 0.9 and abs(q.pos[1] - spot[0]) < 0.9


def _on(q):
    return frozenset(c for c, v in q.on.items() if v)


def _walks(q):
    """q から歩く手だけで行ける状態。跳ばない。スイッチに触れたらそこで止める"""
    on0 = _on(q)
    seen = {search.key(q)}
    queue = [q]
    head = 0
    while head < len(queue):
        p = queue[head]; head += 1
        for act in (('walk', -1), ('walk', 1)):
            r = search.apply(p, act)
            if r is None or _on(r) != on0:
                continue
            k = search.key(r)
            if k not in seen:
                seen.add(k)
                queue.append(r)
    return queue


def walk_only(path, limit=400):
    """どの扉の前からも、歩くだけ（跳ばない・スイッチに触れない）ではほかの扉へ行けないかを調べる。
    扉の前に立てる重力の状態をすべて試す。初めの状態（R を押したとき）と、初めの場所や面から戻った先から行ける状態"""
    lines = search.load(path).splitlines()
    names, spots = _spots(lines)
    text = '\n'.join(lines)
    stands = {}
    for j, spot in enumerate(spots):
        p = search.settle(search.P(search.World(hub_doors._from(lines, spot))))
        if p is not None:
            stands[(j, frozenset())] = p
    todo = [search.settle(search.P(search.World(text)))] + list(stands.values())
    done = set()
    while todo and len(done) < limit:
        start = todo.pop(0)
        k = (round(start.pos[0] * 4), round(start.pos[1] * 4), _on(start))
        if k in done:
            continue
        done.add(k)
        for (p, a, q) in hub_doors._explore_from(start):
            if not q.gr or q.won:
                continue
            for j, spot in enumerate(spots):
                if _near(q, spot) and (j, _on(q)) not in stands:
                    stands[(j, _on(q))] = hub_doors._returned(q)
                    todo.append(stands[(j, _on(q))])
    ok = not todo
    world = search.World(text)
    for (j, on), q in sorted(stands.items(), key=lambda kv: (kv[0][0], sorted(kv[0][1]))):
        reach = sorted(set(i for r in _walks(q) for i, spot in enumerate(spots) if i != j and _near(r, spot)))
        if reach:
            ok = False
            state = ' '.join(sorted(world.sw[c] for c in on)) or '-'
            print('from %-7s with [%s] on: WALKS TO %s' % (names[j], state, ', '.join(names[i] for i in reach)))
    print('walking only: %d door and switch states, %s%s' % (
        len(stands), 'no door reaches another door' if ok else 'NG', ' (stopped at the limit)' if todo else ''))
    return ok


def next_needs_switch(path, firsts):
    """区切りの最初の扉へは、スイッチを使わないと行けないかを見る。
    初めの状態で前の区切りの最後の扉の前に立ち、スイッチを全部外して探す。区切りの中の扉どうしは見ない"""
    lines = search.load(path).splitlines()
    height = len(lines)
    doors = sorted(((height - 1 - r, x) for r, line in enumerate(lines) for x, c in enumerate(line) if c == 'D'))
    ok = True
    for n in firsts:
        i = n - 2
        rows = []
        for r, line in enumerate(lines):
            y = height - 1 - r
            row = ''
            for x, c in enumerate(line):
                if (y, x) == doors[i]: c = 'S'
                elif (y, x) == doors[i + 1]: c = 'G'
                elif c in 'DNPS<>^v': c = ' '
                row += c
            rows.append(row)
        sol, _, _ = search.search('\n'.join(rows))
        if sol is not None:
            ok = False
            print('door %d -> door %d: REACHABLE WITHOUT A SWITCH' % (i + 1, i + 2))
        else:
            print('door %d -> door %d: needs a switch' % (i + 1, i + 2))
    print('the first door of every section needs a switch' if ok else 'some section needs no switch')
    return ok


# 区切りの最初の扉。2-7 は右の島、2-10 は右の壁の穴
SECTION_FIRSTS = (7, 10)

rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
# 2026-12-09 から一画面に収めない（幅と高さの合計が36を超える）。カメラがプレイヤーを追う
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()
print('size %d x %d' % (len(rows[0]), len(rows))); print()

ok = True
ok &= hub_doors.gate(path)
print()
# ほかは関所が開いた後の部屋で確かめる
opened = hub_doors.opened(path)
ok &= walk_only(opened)
print()
ok &= next_needs_switch(opened, SECTION_FIRSTS)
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

# 扉ごとに、要るスイッチが決めたとおりかを見る。
# 塔の左の棚（2-1・2-3・2-5）は <、右の棚（2-2・2-4・2-6）は >。右の島（2-7〜2-9）と右の壁の穴（2-10〜2-19）は >
expected = [{'<'}, {'>'}] * 3 + [{'>'}] * 3 + [{'>'}] * 10
assert HUB.count('D') == len(expected) == 19, (HUB.count('D'), len(expected))
ok &= hub_doors.expect_needs(opened, expected)
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
