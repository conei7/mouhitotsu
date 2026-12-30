# ワールド7（仕掛けの置き場）の小さいマップを書き出して、面の一覧に足し、確かめる。2026-12-31
# 使い方（プロジェクトのフォルダで）:
#   python tools/stage_check/world7.py            今のファイルが下の表と同じかと、解けるかを確かめる
#   python tools/stage_check/world7.py --write    マップを書き出し、面の一覧（catalog.json）に無い物を足す
#
# 作者が遊んで、気に入った仕掛けを自分の面へ取り入れるための物。1つの部屋に仕掛けは1つ。星は置かない。
# 続けて足していく。番号と ID は使い回さない（前の点が別の部屋に付いてしまう）。外すときは OUT に番号を書く。
# 作者がエディタで直した物（catalog.json の edited）は上書きしない。よそのワールドへ移した物も足し直さない。
# 考えと、選ばなかった案は docs/design/仕掛けの置き場.md にある。確かめる計算は quick.mjs。
import io, json, os, subprocess, sys

ROOT, CATALOG, WORLD = 'Assets/Maps/', 'Assets/Maps/catalog.json', 'ワールド7'

# 番号: (気づくこと, マップ)。気づくことは批評の表とエディタに出る。点を付けるページには出ない
PARTS = {
    1: ('見えた順に押すと閉じ込められる', '''
##############
########    ##
########B  G##
########bb####
########    ##
#      a    ##
#1     a0  S##
##############
'''),
    2: ('入れたはずの傾きが消える', '''
##############
#######  k> B#
##############
######    k  #
######    k G#
######   #####
######   #####
#        #####
#       0#####
#        #####
#        #####
#< S     #####
##############
'''),
    3: ('穴が開いても入る前に閉まる', '''
###############
#B        #####
#a        #####
#0  S  ^  #####
#######aaa#####
#######   #####
#######   #####
#######   k   #
#######   k G #
#######aaa#####
#######XXX#####
###############
'''),
    4: ('行って戻ると柱の裏側に閉め出される', '''
################
#B   0       ###
################
#              #
#  G           #
######         #
#       a      #
#       a      #
#       a      #
#       a      #
#>     Sa     <#
################
'''),
    5: ('まん中の壁が閉まって左に残される', '''
#############
#  ^ kG     #
#    k      #
#    k      #
#    k      #
#    k      #
#0S  k    > #
#############
'''),
    6: ('箱のほうが先に穴をふさぐ', '''
############
#########B #
##########k#
#          #
#          #
#S >       #
#########  #
######### 0#
#########  #
#########kk#
#########  #
#########aa#
######### G#
############
'''),
    7: ('箱が次々に落ちて壁が1枚だけ残る', '''
###############
#        ######
#B       BklG##
#a##  ###b#####
#         #####
#1 S ^   0#####
###############
'''),
    8: ('入れたスイッチを箱がすぐ切る', '''
###############
##          k #
##          k #
##          k #
#0          kG#
####     ######
####          #
####          #
####          #
####          #
####  < Sk B 0#
###############
'''),
    9: ('箱をどけると次の箱がゴールの前に落ちる', '''
#################
#B##       2 #B##
#c##         #b##
#^           B G#
#####        a###
#####         ###
#####S 0      ###
#############1###
#################
'''),
    10: ('箱を流すと登る足場が無くなる', '''
###############
#             #
#0            #
#bb###        #
#aa###        #
#  ###B       #
#G ###a   S  >#
#######  ######
#######  X1####
###############
'''),
    11: ('傾きを入れても箱がすぐ打ち消す', '''
##################
#            a   #
#  ##########k   #
#     0      k   #
#            k  G#
#            k####
# < S        k####
#######      k####
#  > B XXXXXXkX###
##################
'''),
    12: ('ゴールの横の床が乗る前に消える', '''
############
#          #
#     S    #
#   #####  #
#   ###G  0#
#   #####aa#
#TTTk      #
#   k      #
#   k0     #
############
'''),
}
# 点が低くて外した番号
OUT = set()
# 無くても解ける物。道をふさぐ箱のように、置く理由があるときだけ書く
SPARE = {
    1: {'B(8,5)'}, 4: {'B(1,10)', '0(5,10)'}, 7: {'B(1,4)', 'B(9,4)', '0(9,1)'},
    9: {'B(14,7)', 'B(13,5)', '1(13,1)'}, 11: {'>(3,1)', 'B(5,1)'}, 12: {'0(10,5)'},
}


def path(n): return f'World7/{n}.txt'


def main():
    write = '--write' in sys.argv
    cat = json.load(io.open(CATALOG, encoding='utf-8'))
    entry = {s['id']: (w, s) for w in cat['worlds'] for s in w['stages']}
    world = next((w for w in cat['worlds'] if w['name'] == WORLD), None)
    if world is None and write:
        world = {'name': WORLD, 'hub': '', 'hubMap': '', 'stages': []}
        cat['worlds'].append(world)
    ok, files = True, []
    for n, (theme, text) in PARTS.items():
        if n in OUT: continue
        text, sid = text.strip('\n'), f'p7_{n}'
        mine = sid not in entry or not entry[sid][1].get('edited')
        file = ROOT + (entry[sid][1]['file'] if sid in entry else path(n))
        if write and mine:
            os.makedirs(os.path.dirname(file), exist_ok=True)
            io.open(file, 'w', encoding='utf-8', newline='\n').write(text)
            if sid not in entry:
                world['stages'].append({'id': sid, 'name': f'7-{n}', 'file': path(n), 'map': '', 'hint': '', 'hintAfterSwitch': False, 'hintUntilOverview': False, 'theme': theme, 'edited': False})
            else:
                entry[sid][1]['theme'] = theme
        if not os.path.exists(file):
            print(f'7-{n} のファイルがまだ無い（--write で書き出す）'); ok = False; continue
        if not mine:
            print(f'7-{n} は作者が直した物なので、表と比べない'); continue
        if io.open(file, encoding='utf-8').read().replace('\r', '').rstrip('\n') != text:
            print(f'7-{n} のファイルが表と違う'); ok = False
        files.append((n, file))
    if write:
        with io.open(CATALOG, 'w', encoding='utf-8', newline='\n') as f: f.write(json.dumps(cat, ensure_ascii=False, indent=4) + '\n')
    if files:
        run = subprocess.run(['node', 'tools/stage_check/quick.mjs', '--check', '--json', *[f for _, f in files]], capture_output=True, encoding='utf-8')
        for (n, _), c in zip(files, json.loads(run.stdout)):
            spare = [x for x in c['spare'] if x not in SPARE.get(n, ())]
            bad = c['problems'] + (['無くても解ける物 ' + ' '.join(spare)] if spare else [])
            print(f"7-{n}  {c['size']}  物{c['things']}  起こす{c.get('events', '?')}回  {' → '.join(c.get('route', []))}  {'×' + '、'.join(bad) if bad else 'よし'}")
            ok &= not bad
    print('ALL OK' if ok else 'SOMETHING FAILED')
    return 0 if ok else 1


if __name__ == '__main__': sys.exit(main())
