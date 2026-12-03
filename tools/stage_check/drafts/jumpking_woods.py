# ジャンプキングの最初の森5画面の下書き。半重力のワールドで再検討する。
# 参考: https://steamcommunity.com/app/1061090/images/ の FULL MAP
# 横の位置と地形の塊を残して高さを圧縮する。動きはこのゲームのまま。
import argparse
from pathlib import Path
import sys
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

import search
from stagekit import Canvas, check, each_needed, finish, write

WIDTH = 24
HEIGHT = 43
# (足場の上の高さ, 左端, 右端, 厚さ)。高さは外枠の床から数える。
SHAPES = {
    # 1画面め。低い広場と両岸と中央上の大きな浮島。
    'camp island': (6, 9, 14, 2),
    # 2画面め。右下から中央を経て左上へ渡る。
    'lower right island': (8, 15, 19, 1),
    'middle island': (10, 12, 16, 1),
    'right ledge': (10, 20, 23, 2),
    'upper island': (12, 6, 9, 3),
    'left cliff': (12, 0, 3, 4),
    # 3画面め。2本の細い木の足場と段付きの大きな島。
    'lower wood left': (15, 10, 12, 1),
    'lower wood right': (15, 16, 18, 1),
    'right wood ledge': (16, 21, 23, 1),
    'stepped island': (18, 9, 16, 1),
    'island raised end': (19, 14, 16, 1),
    'upper square': (21, 8, 10, 1),
    'raven ledge': (21, 0, 2, 1),
    # 4画面め。太い木の根元と幹の中の足場と両側の枝。
    'tree root island': (24, 6, 9, 2),
    'left root ledge': (26, 0, 2, 1),
    'lower trunk': (26, 6, 9, 1),
    'right trunk': (27, 14, 16, 2),
    'left trunk': (29, 6, 8, 2),
    'right tree ledge': (29, 21, 23, 1),
    # 5画面め。左右の枝から上の3枚の葉へ。
    'red branch left': (31, 5, 7, 1),
    'red branch right': (31, 15, 17, 1),
    'left high ledge': (33, 0, 2, 1),
    'right high branch': (33, 13, 15, 1),
    'right high ledge': (34, 21, 23, 1),
    'right crown leaf': (36, 14, 16, 1),
    'middle crown leaf': (37, 10, 12, 1),
    'left crown leaf': (38, 6, 8, 1),
    'left crown ledge': (36, 0, 3, 1),
    'crown': (40, 7, 16, 1),
}

def build():
    c = Canvas(WIDTH, HEIGHT)
    c.box(HEIGHT - 3, HEIGHT - 1, 0, 5)
    c.box(HEIGHT - 3, HEIGHT - 1, 18, 23)
    for y, left, right, depth in SHAPES.values():
        c.box(HEIGHT - y, HEIGHT - y + depth - 1, left, right)
    # 島の底の形を細くする。全部を同じ薄い横棒にはしない。
    for y, left, right in ((4, 10, 13), (7, 18, 19), (39, 10, 16)):
        c.span(HEIGHT - y, left, right)
    c.put(HEIGHT - 1, 11, 'S')
    # 木の冠からさらに上へ抜けてゴールする。
    c.put(0, 15, 'G')
    return c.text()

def parts():
    # 元の森には両側の岸と枝の選択肢がある。画面ごとの足場群が必要なことを見る。
    groups = [
        ['camp island'],
        ['lower right island', 'middle island', 'right ledge'],
        ['upper island', 'left cliff'],
        ['lower wood left', 'lower wood right', 'right wood ledge'],
        ['stepped island', 'island raised end', 'upper square', 'raven ledge'],
        ['tree root island'],
        ['left root ledge', 'lower trunk', 'right trunk', 'left trunk', 'right tree ledge'],
        ['red branch left', 'red branch right', 'left high ledge', 'right high branch', 'right high ledge'],
        ['right crown leaf', 'middle crown leaf', 'left crown leaf', 'left crown ledge'],
        ['crown'],
    ]
    out = {str(i + 1): [(HEIGHT - y + d, left, right)
                        for name in names for y, left, right, depth in [SHAPES[name]]
                        for d in range(depth)] for i, names in enumerate(groups)}
    out['1'].append((HEIGHT - 4, 10, 13))
    out['2'].append((HEIGHT - 7, 18, 19))
    out['10'].append((HEIGHT - 39, 10, 16))
    out['banks'] = [(r, left, right) for r in range(HEIGHT - 3, HEIGHT)
                    for left, right in ((0, 5), (18, 23))]
    return out

def main():
    parser = argparse.ArgumentParser(description='半重力のワールドで見直すJK案を書き出して確かめる')
    parser.add_argument('out', nargs='?', default='Library/stage_check/jumpking_draft')
    args = parser.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    text = write(args.out, 'jumpking_woods', build())
    search.SLOW_MOVES = True
    check('JK draft', text, wide=True)
    each_needed('JK draft', text, parts())
    finish()

if __name__ == '__main__':
    main()
