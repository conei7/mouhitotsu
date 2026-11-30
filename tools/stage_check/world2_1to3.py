import sys, os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage
from stage import solve
stage.SPIKE_HALF = 0.3
base = sys.argv[1]
def M(n): return open(os.path.join(base, n + '.txt')).read()
always = lambda p: True
gx = lambda v: (lambda p: p.pos[0] >= v and p.gr)
print('--- 2-1')
solve('2-1 intended', M('2-1'), [(always, ('h', 1)), (gx(5.0), ('jump', 0))])
for x0 in (3.5, 4.5, 6.0, 6.8): solve('2-1 jump at x>=%.1f' % x0, M('2-1'), [(always, ('h', 1)), (gx(x0), ('jump', 0))])
solve('2-1 no jump (should fail)', M('2-1'), [(always, ('h', 1))], maxt=8)
print('--- 2-2')
solve('2-2 intended', M('2-2'), [(always, ('h', 1)), (gx(10.9), ('h', 0)), (lambda p: p.h == 0 and p.gr, ('jump', 0))])
solve('2-2 normal gravity jump (should fail)', M('2-2').replace('^', ' '), [(always, ('h', 1)), (gx(10.9), ('h', 0)), (lambda p: p.h == 0 and p.gr, ('jump', 0))], maxt=6)
for x0 in (10.2, 10.5, 11.5, 11.8): solve('2-2 stop at x>=%.1f' % x0, M('2-2'), [(always, ('h', 1)), (gx(x0), ('h', 0)), (lambda p: p.h == 0 and p.gr, ('jump', 0))], maxt=8)
print('--- 2-3')
for x0 in (5.4, 5.6, 6.0, 6.5, 7.0, 7.1): solve('2-3 running jump at x>=%.1f' % x0, M('2-3'), [(always, ('h', 1)), (gx(x0), ('jump', 0))], maxt=8)
for x0 in (6.0, 6.5, 7.0, 7.1): solve('2-3 no switch x>=%.1f (should fail)' % x0, M('2-3').replace('>', ' '), [(always, ('h', 1)), (gx(x0), ('jump', 0))], maxt=8)
solve('2-3 walk into pit (should die)', M('2-3'), [(always, ('h', 1))], maxt=8)
solve('2-3 E diagonal jump at 6.5', M('2-3'), [(always, ('h', 1)), (gx(6.5), ('jump', 1))], maxt=8)
