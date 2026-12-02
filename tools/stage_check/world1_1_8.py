# 画面の 1-8（World1/1-7.txt）。初代マリオ 1-1 の地上をブロックとトゲに置き換える。
# 参考: https://www.mariowiki.com/File:SMB_NES_World_1-1_Map.png
# 地形の横の位置と穴の幅は元のまま。敵は出現する位置のトゲにする。
# 3マスの固定ジャンプに合わせて低い空中ブロックは1マス下げる。
# 高い空中ブロックは2マス下げる。4マスの土管は3マスにする。
# 地下への移動と壊れるブロックは無い。土管も ? ブロックも # で作る。
import argparse
from pathlib import Path

from stagekit import Canvas, check, finish, write
import search


def build():
    c = Canvas(208, 15)
    ground = 13
    c.box(ground, 14, 0, 207)
    for left, right in ((69, 70), (86, 88), (153, 154)):
        c.span(ground, left, right, ' ').span(14, left, right, 'X')

    # 最初の1個と5個のブロック。その上の1個。
    # 中盤の長い列と単独のブロック。終盤の土管の上の4個。
    for left, right in ((16, 16), (20, 24), (77, 79), (94, 94),
                        (100, 101), (106, 106), (109, 109), (112, 112),
                        (118, 118), (129, 130), (168, 171)):
        c.span(10, left, right)
    for left, right in ((22, 22), (80, 87), (91, 94), (109, 109),
                        (121, 123), (128, 131)):
        c.span(7, left, right)

    # 4本の土管と後半の2本。上限を3マスにする以外は元の幅と位置。
    for x, height in ((28, 2), (38, 3), (46, 3), (57, 3), (163, 2), (179, 2)):
        c.box(ground - height, ground - 1, x, x + 1)

    # 小さな上り下り。2回めは頂上のすぐ先が穴になる。
    for x, height in ((134, 1), (135, 2), (136, 3), (137, 4),
                      (140, 4), (141, 3), (142, 2), (143, 1),
                      (148, 1), (149, 2), (150, 3), (151, 4), (152, 4),
                      (155, 4), (156, 3), (157, 2), (158, 1)):
        c.box(ground - height, ground - 1, x, x)
    for x in range(181, 190):
        height = min(x - 180, 8)
        c.box(ground - height, ground - 1, x, x)
    # 4マスの壁に挟まれた谷は底を1マス上げる。落ちても3マスの跳びで出られる。
    c.span(ground - 1, 138, 139)

    # 敵は踏めない。2匹の組は隣り合わせにする。1マスの隙間へ落ちる詰みを防ぐ。
    for x in (22, 40, 51, 52, 97, 98, 107, 114, 115, 124, 125, 128, 129, 174, 175):
        c.put(ground - 1, x, 'X')
    # 上の2匹は右へ寄せる。踏めないトゲへ着地しないよう左に着地点を残す。
    for x in (83, 84):
        c.put(6, x, 'X')

    # 旗の台でゴール。右にはブロックで城の形を置く。
    c.put(12, 198, '#').put(11, 198, 'G')
    c.box(10, 12, 202, 206).box(8, 9, 203, 205)
    c.put(12, 2, 'S')
    return c.text()


def main():
    parser = argparse.ArgumentParser(description='1-8 の面を書き出して確かめる')
    parser.add_argument('out', nargs='?', default='Assets/Maps/World1')
    args = parser.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    text = write(args.out, '1-7', build())
    search.SLOW_MOVES = True
    check('1-8', text, wide=True, margin=True)
    finish()


if __name__ == '__main__':
    main()
