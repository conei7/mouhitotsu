# world5.py の先頭（確かめる部品: stage・each_needed・star_needs など）だけを読み込む。
# ワールド5の面の下書きを、Assets/Maps に書かずに確かめるときに使う。マップは Library/stage_check/drafts に書く。
# 使い方（下書きのスクリプトで）:
#   import os, sys; sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
#   from w5kit import *
#   stage('d5-01', MAP, '0 >'); finish()   # 使える関数と引数は world5.py の先頭を見る
import io, os, sys
_SC = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _SC)
_OUT = os.path.normpath(os.path.join(_SC, '..', '..', 'Library', 'stage_check', 'drafts'))
_src = io.open(os.path.join(_SC, 'world5.py'), encoding='utf-8').read()
_cut = _src.index('# ---------------------------------------------------------------- 5-1 ')
_argv = sys.argv
sys.argv = [_argv[0], _OUT]
exec(compile(_src[:_cut], os.path.join(_SC, 'world5.py'), 'exec'), globals())
sys.argv = _argv
