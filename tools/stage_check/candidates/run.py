# 足す面の候補を1つ、ワールドのスクリプトの頭（確かめの関数）と一緒に動かす。
# 使い方: python tools/stage_check/candidates/run.py a2-12 出力フォルダ
# 名前の2文字めがワールドの番号。候補の一覧と判定は docs/design/面の候補.md にある。
import sys
from pathlib import Path
here = Path(__file__).resolve().parent
root = here.parent
cid, out = sys.argv[1:3]
world = root / ('world%s.py' % cid[1])
prefix = world.read_text(encoding='utf-8').split('# ----------------------------------------------------------------')[0]
sys.path.insert(0, str(root))
sys.dont_write_bytecode = True
sys.argv = [str(world), out]
g = {'__file__': str(world), '__name__': '__main__'}
exec(compile(prefix, str(world), 'exec'), g)
exec(compile((here / (cid + '.py')).read_text(encoding='utf-8-sig'), cid + '.py', 'exec'), g)
g['finish']()
