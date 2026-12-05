# ワールド1（何もなし）のマップ部屋を書き出し、扉に届くことと、どの扉からも初めの場所へ戻れることを確かめる
# 使い方: python tools/stage_check/hub_world1.py Assets/Maps/World1
#
# 扉は下にあるものから順に 1, 2, 3... と面を割り当てる（同じ高さなら左から）。
# 部屋の作り（仕掛けは無い。跳ぶだけで登っていく）
# - 左の床: 1-1・1-2 の扉。何も要らない。
# - トゲの向こうの床: 1-3・1-4 の扉。トゲを跳び越す。
# - 右の台の上: 1-5・1-6 の扉。3マスの段を上がる。
# - まん中の浮いた足場: 1-7〜1-9 の扉。台の左端から、もう3マス上がる。
# - 左上の足場: 1-10 の扉と、次のワールドへの扉（N）。浮いた足場の左端から、さらに3マス上がる。
# どこから落ちても床か下の段に着くだけで、トゲの上には落ちない。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, hub_doors

HUB = '''
######################
#                    #
#N  D                #
######               #
#                    #
#       D D D        #
#     #########      #
#                    #
#                 D D#
#               ######
#               ######
# S D D XXX D D ######
######################
'''.strip('\n')

out = sys.argv[1]
os.makedirs(out, exist_ok=True)
rows = HUB.split('\n')
assert len(set(len(r) for r in rows)) == 1, [len(r) for r in rows]
assert len(rows[0]) + len(rows) <= 36, 'too big for the whole-room camera'
path = os.path.join(out, 'hub.txt')
io.open(path, 'w', newline='\n').write(HUB)
print(HUB); print()

ok = hub_doors.main(path)
ok = hub_doors.returns(path) and ok
# 面から戻ると、入る前の仕掛けの状態のまま扉の前に立つ（HubMemory.cs）
ok = hub_doors.remembered(path) and ok
ok = hub_doors.spacing(path) and ok


def goal_at(x, y_row):
    """扉をすべて消し、(x, 行) にゴールを置いたマップ"""
    g = [list(r.replace('D', ' ').replace('N', ' ')) for r in rows]
    g[y_row][x] = 'G'
    return '\n'.join(''.join(r) for r in g)


def expect_unsolvable(name, text):
    sol, _, _ = search.search(text)
    good = sol is None
    print('%-60s %s' % (name, 'ok' if good else 'NG'))
    return good


# 浮いた足場は床から直接は届かない
floor_only = '\n'.join(r if i < 8 else r.replace('######', '      ') if i < 11 else r.replace(' ######', '       ')
                       for i, r in enumerate(goal_at(10, 5).split('\n')))
ok = expect_unsolvable('door 8 without the block on the right (should not be solvable)', floor_only) and ok

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
