# world2.py の確かめる部品（stage・firm・star_needs_switch・no_zero_g・needed_each など）だけを読み込む。
# ワールド2の面の下書きを、Assets/Maps に書かずに確かめるときに使う。マップは Library/stage_check/drafts に書く。
# 使い方（下書きのスクリプトで）:
#   import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
#   from w2kit import *
#   stage('d2-04', MAP, '> <'); star_needs_switch('d2-04'); no_zero_g('d2-04', MAPS['d2-04']); firm('d2-04'); finish()
import io, os, sys
_SC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _SC)
_OUT = os.path.normpath(os.path.join(_SC, '..', '..', 'Library', 'stage_check', 'drafts'))
_src = io.open(os.path.join(_SC, 'world2.py'), encoding='utf-8').read()
_cut = _src.index('# ---------------------------------------------------------------- 2-1 ')
_argv = sys.argv
sys.argv = [_argv[0], _OUT]
exec(compile(_src[:_cut], os.path.join(_SC, 'world2.py'), 'exec'), globals())
sys.argv = _argv
