# quick.mjs（Node の速い計算）が search.py と同じ答えを出すかを見る。stage.py か quick.mjs を直したら流す。
#   python tools/stage_check/quick_same.py [マップ.txt ...]      何も渡さなければ、今の一覧の面を軽いものから順に比べる
#   --budget 60   比べるのをやめるまでの秒数。残った面の数は最後に出す
import io, json, os, subprocess, sys, time
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search
search.SLOW_MOVES = True
HERE = os.path.dirname(os.path.abspath(__file__))


def main(argv):
    budget = float(argv[argv.index('--budget') + 1]) if '--budget' in argv else 60.0
    files = [a for a in argv if a.endswith('.txt')]
    if not files:
        cat = json.load(io.open('Assets/Maps/catalog.json', encoding='utf-8'))
        files = ['Assets/Maps/' + s['file'] for w in cat['worlds'] for s in w['stages']]
    out = subprocess.run(['node', os.path.join(HERE, 'quick.mjs'), '--json'] + files, capture_output=True, text=True, encoding='utf-8')
    if out.returncode:
        sys.exit(out.stderr)
    fast = [json.loads(line) for line in out.stdout.splitlines()]
    fast.sort(key=lambda r: r['states'] or 1e9)
    t0, same, bad, left = time.time(), 0, 0, 0
    for r in fast:
        if time.time() - t0 > budget:
            left += 1
            continue
        text = search.load(r['file'])
        path, nodes, status = search.search(text)
        states, dead, _ = search.dead_ends(text)
        slow = dict(status=status, nodes=nodes, path=search.summarize(path) if path else '', states=states, dead=dead)
        diff = {k: (slow[k], r[k]) for k in slow if slow[k] != r[k] and not (k in ('states', 'dead') and r[k] is None)}
        same += not diff
        bad += bool(diff)
        print('%-40s %s  states=%s' % (r['file'].replace('Assets/Maps/', ''), 'ok' if not diff else 'NG ' + str(diff), r['states']), flush=True)
    print('same %d, different %d, not compared %d' % (same, bad, left))
    sys.exit(1 if bad else 0)


main(sys.argv[1:])
