# 2026-12-24 に入れ替えた面のうち、新しいファイルになった14面を書き出して確かめる。
# 使い方（プロジェクトのフォルダで）: python tools/stage_check/remake_1224.py [--write] [4-31 ...]
#   面の番号を渡すと、その面だけを見る。全部だと10分ほどかかるので、分けて並べて動かすとよい。
#   --write を付けるとマップを Assets/Maps へ書く。付けなければ、いまあるマップが下の表と同じかと、解けるかだけを見る。
#   エディタで直した面（catalog.json の edited）は書き換えない。
# 理由は docs/decisions/2026-12-24-点の低い面を入れ替える.md にある。
# ワールド3の9面は 2026-12-13 の比べで作者がマップに★2を付けた案。元は Assets/Maps/Contest/w3-2026-12-13 にある。
#   星は作者の点が★2だった4面だけ残した。残りは星を外した。星は作者がエディタで置く。
# 自分で組んだ5面は「最初は〜と思うが、実は〜」を先に決めてから組んだ。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import stage, search, stagekit
stage.SPIKE_HALF = 0.3
search.SLOW_MOVES = True

ROOT = 'Assets/Maps/'
CONTEST = ROOT + 'Contest/w3-2026-12-13/'
# ファイル → (元の案, 星を残すか)
FROM = {
    'World3/3-36': ('3-2-A', False), 'World3/3-37': ('3-11-A', True), 'World3/3-38': ('3-17-A', True),
    'World3/3-39': ('3-18-B', True), 'World3/3-40': ('3-4-A', False), 'World3/3-41': ('3-15-B', False),
    'World3/3-42': ('3-2-C', False), 'World3/3-43': ('3-19-B', True), 'World3/3-44': ('3-21-C', False),
}
# 案の形を直した面。中身はこちらを使う
FIXED = {
    # 2026-12-28 に2つ直した。考えは変えていない
    #   橋を床と同じ高さにした。傾いているときは走って跳んでも0.4マスしか上がらず、1マスの段の橋へ戻れなかった
    #   池の左の足場を2マス広げた。岸のふちから飛び越えると < の上に着き、傾きが消えていた
    'World3/3-42': ('''
#######################
#  lk    ##############
#  lk    ##############
# Glk    ##############
#####    ##############
#   b     XXXX        #
#   b                 #
#####                 #
#                     #
#                     #
#1  <            S   0#
########kkkkkkkk#######
########XXXXXXXX#######''', [('<', 4, 10), ('0', 21, 10)]),
}
# ファイル → (マップ, 外すと解けなくなるべき物)。物は (文字, 列, 上から数えた行)
MAPS = {
    # 最初は > を踏むほど遠くへ跳べて良いと思うが、実は2つ取ると1つめの島を飛び越える。1つで跳び、島の > を足してから広い穴を跳ぶ
    'World2/2-33': ('''
###############################################
#                                             X
#                                             X
#                                             X
#                                             X
#S  >    >         >                      G   X
###########XXXXXX#####XXXXXXXXXXXXXXXXXXX####XX
###############################################''', []),
    # 最初はゴールのある左から柱を登ると思うが、実は < で登れるのは柱の右の面。> で左の面を登ると右のトゲへ飛ぶ
    'World2/2-34': ('''
####################
####X              X
#G      ^          X
###X    #          X
###X    #          X
###X    #          X
#       #          X
#       #          X
#                  #
#                  #
#   < S      >     #
####################''', [('^', 8, 2), ('<', 4, 10)]),
    # 最初は0を押して開いた戸へ走ると思うが、実は落ちた箱も0を踏んで戸を閉める。箱を頭で受け止めるか、> で箱をどけて踏み直す
    'World4/4-31': ('''
######################
#############B########
#############a########
#####                #
#####                #
#####                #
#G  a                #
########     0   S  >#
######################''', [('0', 13, 7)]),
    # 最初は近い > で箱を流すと思うが、実は流すと箱は戻らない。先に箱を踏み台にして左上の1を押す
    'World4/4-32': ('''
######################
#              #######
#              #######
#1             #######
####           #######
#              #######
#              #######
#    B  S  >    ba G##
##############X#######
##############0#######
######################''', [('1', 1, 3), ('B', 5, 7), ('>', 11, 7), ('0', 14, 9)]),
    # 最初は近い0で箱を落とすと思うが、実は先に落とすと2つが横に並ぶだけ。先に < で下の箱を寄せてから落とす
    # 2026-12-28 に台を左へ1マス伸ばした。重ねた箱の右端からしか台に届かなかった
    'World4/4-33': ('''
####################
#B##################
#a##################
#           ########
#           ########
#          G########
#     ##############
#                  #
#                  #
#                  #
#   B  S  0      < #
####################''', [('B', 1, 1), ('B', 4, 10), ('0', 10, 10), ('<', 17, 10)]),
}


def main():
    write = '--write' in sys.argv
    maps = {f: (m.strip('\n'), need) for f, (m, need) in MAPS.items()}
    for f, (src, star) in FROM.items():
        t = io.open(CONTEST + src + '.txt', encoding='utf-8').read().replace('\r', '').strip('\n')
        maps[f] = (t if star else t.replace('*', ' '), [])
    maps.update((f, (m.strip('\n'), need)) for f, (m, need) in FIXED.items())
    ok_all = True
    edited = stagekit.edited_files()
    only = [a for a in sys.argv[1:] if not a.startswith('-')]
    for f in sorted(maps):
        if only and f.split('/')[1] not in only:
            continue
        text, need = maps[f]
        path = ROOT + f + '.txt'
        if write and f + '.txt' not in edited:
            io.open(path, 'w', encoding='utf-8', newline='\n').write(text)   # 終わりに改行を付けない（ゲームが空の行も数えるため）
        now = io.open(path, encoding='utf-8').read().replace('\r', '').strip('\n') if os.path.exists(path) else ''
        ok = len(set(map(len, text.split('\n')))) == 1 and (now == text or f + '.txt' in edited)
        sol = search.search(now or text)[0]
        ok = ok and sol is not None
        for ch, x, r in need:
            rows = text.split('\n')
            assert rows[r][x] == ch, (f, ch, x, r, rows[r][x])
            rows[r] = rows[r][:x] + ' ' + rows[r][x + 1:]
            free = search.search('\n'.join(rows))[0] is not None
            if free:
                ok = False
                print('   %s: %s を外しても解ける' % (f, ch))
        ok_all = ok_all and ok
        print('%-14s %s  %s' % (f, 'ok' if ok else 'NG', search.summarize(sol)[:100] if sol else '解けない'), flush=True)
    print('ALL OK' if ok_all else 'SOMETHING FAILED')


if __name__ == '__main__':
    main()
