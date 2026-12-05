# ワールド7のマップ部屋を書き出し、扉ごとに届くかどうかと要るものを自動探索で調べる
# 使い方: python tools/stage_check/hub_world7.py Assets/Maps/World7
#
# 部屋の作り（7-8 と同じ仕掛けが1つだけある。箱は左の通路の奥から出て、床を右へ滑る）
# - 左の床: 前のワールドへの扉（P）と 7-1・7-2 の扉。何も要らない。
# - 屋根の上の小部屋: 7-3・7-4 の扉。入口の壁（c）は、通路の中のボタンを箱が踏むと開く。
# - 大きな台の上: 7-5〜7-8 の扉。台は4マス。台の出入口の壁（a）の前で止まった箱を足場にして上がる。
# - 右の崖の上: 7-9・7-10 の扉。台の上のボタンで出入口を開け、箱を呼び戻して送り直すと、箱が崖の下まで行く。
#
# 部屋で R を押すかやられると、仕掛けは初めの状態に戻る。そのときも
# どの扉の前からでも、仕掛けなしで左の床へ戻れるようにしてある。
# 箱のある部屋なので、面から戻ったときも仕掛けは覚えない（HubMemory.cs）。戻ると初めの状態になる。
# - 小部屋の奥と、台の下の出入口の奥には、内側から壁を開けるボタンがある。外からは届かない。
#   出入口のボタンは跳んで触れる高さにある。下を通る箱は触れない。
#   出口から2マス奥に置く。出口のそばだと、崖の下の箱から降りるときに触れて閉めてしまう。
# - 台と崖は、降りるだけなら何も要らない。
#
# 部屋全体が映るように、幅と高さの合計を36マスに収めている。そのために扉は隣り合わせに並べた。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, hub_doors

stage.SPIKE_HALF = 0.3

HUB = '''
###########################
#                    #    #
#                    #    #
#####           DDDD0#  DD#
#   c#          ######  ###
#2DDc>          ######  ###
##########      a  0    ###
#B XXX<X2XP DDS a      N###
###########################'''.strip()

assert len(set(len(r) for r in HUB.split('\n'))) == 1, '行の長さが揃っていない'
out = sys.argv[1]
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()

ok = True

# 1. どの扉も初めの場所から届く
ok &= hub_doors.main(path)
print()

# 2. どの扉の前からでも、初めの場所へ戻れる
ok &= hub_doors.returns(path)
print()
ok &= hub_doors.remembered(path)
print()

# 3. 全部の手順について、扉の場所ごとの決まりを確かめる
#    （箱を外して調べる方法では分からない。箱が無いと重力が戻らず、壁を歩いて上がれてしまうため）
#    小部屋は上の「needs > B 2」で足りる。箱とボタンのどちらを外しても届かない。
plain = '\n'.join(''.join(' ' if c in 'DNP' else c for c in row) for row in HUB.split('\n'))
moves = search.explore(plain)
on_floor = lambda p: p.gr and p.n == (0, 1)
in_room = lambda p: on_floor(p) and abs(p.pos[1] - 2.9) < 0.2 and p.pos[0] < 3.6
on_block = lambda p: on_floor(p) and abs(p.pos[1] - 4.9) < 0.2 and 15.5 < p.pos[0] < 21
right_floor = lambda p: on_floor(p) and p.pos[1] < 1.5 and p.pos[0] > 21.5
on_cliff = lambda p: on_floor(p) and abs(p.pos[1] - 4.9) < 0.2 and p.pos[0] > 23.5
past_gate = lambda p: p.pos[0] > 21.5 or (p.pos[1] < 3.0 and p.pos[0] > 16.6)      # 出入口の中か、台の右側
rules = [
    # 台へ上がるとき、箱は通路の外にある（送ってある）
    ('block needs the box out', lambda p, q: on_block(q) and not on_block(p) and p.boxes[0][0] < 9),
    # 台の右側へ出るとき、出入口は開いている
    ('going right needs the doorway open', lambda p, q: p.pos[0] < 16.0 and past_gate(q) and not (p.tog.get(0) or q.tog.get(0))),
    # 崖へ上がるとき、箱は崖の下にある
    ('cliff needs the box below it', lambda p, q: on_cliff(q) and not on_cliff(p) and not (abs(p.boxes[0][0] - 23) < 1.2)),
]
line = 'hub    moves=%d' % len(moves)
for label, broken in rules:
    bad = [(p, a, q) for p, a, q in moves if broken(p, q)]
    line += '  [%s: %s]' % (label, 'ok' if not bad else 'NG %d' % len(bad))
    if bad:
        ok = False
        p, a, q = bad[0]
        print('    NG', label, 'player (%.1f,%.1f) %s -> (%.1f,%.1f) boxes %s -> %s tog %s' % (p.pos[0], p.pos[1], a, q.pos[0], q.pos[1], p.boxes, q.boxes, q.tog))
print(line)
for name, reached in (('room', in_room), ('block', on_block), ('right floor', right_floor), ('cliff', on_cliff)):
    count = sum(1 for p, a, q in moves if reached(q))
    print('    %-12s reached in %d moves' % (name, count))
    ok &= count > 0

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
