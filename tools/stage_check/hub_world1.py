# ワールド1（何もなし）のマップ部屋を書き出し、扉に届くこと・戻れること・関所が N をふさぐことを確かめる
# 使い方: python tools/stage_check/hub_world1.py Assets/Maps/World1
#
# 扉は下にあるものから順に 1, 2, 3... と面を割り当てる（同じ高さなら左から）。
# 部屋の作り（2026-12-06 に作り直した。仕掛けは無い。跳ぶだけで登っていく）
# - 床: 1-1 と、トゲの向こうの 1-2。
# - 1段め（3マス上）: 左の台の 1-3、右の台の 1-4。
# - 2段め（6マス上）: まん中の台の 1-5、右の壁の棚の 1-6。
# - 3段め（9マス上）: 左の台の 1-7、右の台の 1-8・1-9。右の壁の上の棚に 1-10。
# - 次のワールドへの扉（N）は左上の台の奥にあり、関所（=）が天井までふさぐ。面を半分クリアすると消える。
# 段は左右に互い違いに置く。真上に段を重ねないので、跳んで頭を打つ所が無い。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, hub_doors

HUB = '''
######################
#  =                 #
#  =                D#
#N = D       D  D  ###
#######     ######   #
#                    #
#         D         D#
#       #####     ####
#                    #
#  D          D      #
# ####       ####    #
#                    #
#  S   D   XX    D   #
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

ok = hub_doors.gate(path)
print()
opened = hub_doors.opened(path)
ok = hub_doors.main(opened) and ok
ok = hub_doors.returns(opened) and ok
ok = hub_doors.remembered(opened) and ok
ok = hub_doors.spacing(opened) and ok
ok = hub_doors.tour(opened) and ok
print()

# 1段めの台が無いと、2段めより上へは届かない（床から直接は届かない）
height = len(rows)
no_step = [list(r) for r in search.load(opened).split('\n')]
for x in list(range(2, 6)) + list(range(13, 17)):
    no_step[height - 1 - 3][x] = ' '
for r in no_step:
    for i, c in enumerate(r):
        if c in 'DN':
            r[i] = ' '
no_step[height - 1 - 7][10] = 'G'
sol, _, _ = search.search('\n'.join(''.join(r) for r in no_step))
print('door 5 without the first steps: %s' % ('not reachable ok' if sol is None else 'REACHABLE NG'))
ok = sol is None and ok
os.remove(opened)

print()
print('ALL OK' if ok else 'SOMETHING FAILED')
