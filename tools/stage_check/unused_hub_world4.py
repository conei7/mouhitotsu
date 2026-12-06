# 外したワールド4（スイッチ）のマップ部屋を書き出し、扉に届くこと・戻れること・仕掛けを飛ばせないことを確かめる
# 使い方: python tools/stage_check/unused_hub_world4.py Assets/Maps/Unused/World4
#
# 部屋の作り（切り替え壁を、扉・足場・橋の3通りに使う）
# - 左の床: 前のワールドへの扉（P）と 4-1・4-2 の扉。何も要らない。
# - 扉（a）の向こうの床: 4-3・4-4 の扉。左の床の宙のボタン（0）で扉を開ける。
# - 右の台の上: 4-5〜4-7 の扉。台は4マス。宙のボタン（1）で台の手前に足場（l）を出す。
# - 左上の足場: 4-8〜4-10 の扉と、次のワールドへの扉（N）。台の上の宙のボタン（2）で橋（m）をかける。
#
# 部屋で R を押すかやられると、仕掛けは初めの状態に戻る。
# 面から戻ると、その面の扉の前に、入る前の仕掛けの状態のまま立つ（HubMemory.cs）。確かめるのは hub_doors.remembered。
# - 扉（a）のすぐ内側の床にもボタン（0）がある。内側から歩いて扉へ向かうと、踏んで開く。
#   外から入るときも踏むので、通った後ろで扉が閉じる。
# - 台と左上の足場は、降りるだけなら何も要らない。
# - 扉（a）の柱の上には、台から跳んでも届かない。届くと、橋なしで左上の足場へ行けてしまう。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
########################
#                      #
#                  2   #
#                      #
#N D DD                #
#######mmmmmmmmm    DDD#
#    0  a      1  ######
#       a         ######
#       a         ######
#PS D D a0 D D   l######
########################'''.strip()

rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
assert len(rows[0]) + len(rows) <= 36, 'too big for the whole-room camera'
out = sys.argv[1]
os.makedirs(out, exist_ok=True)
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()

ok = True
ok &= hub_doors.main(path)
print()
ok &= hub_doors.returns(path)
print()
ok &= hub_doors.remembered(path)
print()

# 全部の手順について、場所ごとの決まりを確かめる
plain = '\n'.join(''.join(' ' if c in 'DNP' else c for c in row) for row in rows)
moves = search.explore(plain)
on_floor = lambda p: p.gr and p.n == (0, 1)
left_floor = lambda p: on_floor(p) and p.pos[1] < 1.5 and p.pos[0] < 7.6
inner_floor = lambda p: on_floor(p) and p.pos[1] < 1.5 and 8.4 < p.pos[0] < 16.4
on_block = lambda p: on_floor(p) and abs(p.pos[1] - 4.9) < 0.2 and p.pos[0] > 17.5
on_ledge = lambda p: on_floor(p) and abs(p.pos[1] - 5.9) < 0.2 and p.pos[0] < 6.9
door_open = lambda p: bool(p.tog.get(0))
pressed = lambda q, ch: any(e[0] == 'button' and e[2] == ch for e in q.log)      # その1手の間に踏んだか
step_out = lambda p: bool(p.tog.get(1))
bridge_out = lambda p: bool(p.tog.get(2))
rules = [
    # 左の床から扉の向こうへ行くとき、扉は開いている
    ('the door must be open to pass', lambda p, q: left_floor(p) and inner_floor(q) and not (door_open(p) or pressed(q, 0))),
    # 台へ上がるとき、足場は出ている
    ('the block needs the step', lambda p, q: on_block(q) and not on_block(p) and p.pos[1] < 4.0 and not (step_out(p) or pressed(q, 1))),
    # 左上の足場へ上がるとき、橋はかかっている
    ('the ledge needs the bridge', lambda p, q: on_ledge(q) and not on_ledge(p) and not (bridge_out(p) or pressed(q, 2))),
]
line = 'hub    moves=%d' % len(moves)
for label, broken in rules:
    bad = [(p, a, q) for p, a, q in moves if broken(p, q)]
    line += '  [%s: %s]' % (label, 'ok' if not bad else 'NG %d' % len(bad))
    if bad:
        ok = False
        p, a, q = bad[0]
        print('    NG', label, 'player (%.1f,%.1f) %s -> (%.1f,%.1f) tog %s -> %s' % (p.pos[0], p.pos[1], a, q.pos[0], q.pos[1], p.tog, q.tog))
print(line)
for name, reached in (('inner floor', inner_floor), ('block', on_block), ('ledge', on_ledge)):
    count = sum(1 for p, a, q in moves if reached(q))
    print('    %-12s reached in %d moves' % (name, count))
    ok &= count > 0

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
