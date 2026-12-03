# 画面の1-7（World1/1-10.txt）。天井を使う所と避ける所を見分ける。
# 道中は低い跳び・長い跳び・高い足場への跳び・着地点を選ぶ跳び。
# 星は本線から離れた上の3段を渡って取り帰り道も通す。
import argparse
from pathlib import Path

import search
from stagekit import Canvas, check, each_needed, finish, play, ways_needed, window, write

WIDTH = 40
HEIGHT = 19
THEME = '天井を使う所と避ける所を見分ける。星は高い足場を往復する'

def build():
    c = Canvas(WIDTH, HEIGHT)
    def box(low, high, left, right, ch='#'):
        c.box(HEIGHT-high, HEIGHT-low, left, right, ch)
    # 本線の床。3マスの穴と5マスの穴と高い着地点を使い分ける。
    for left, right, y in ((0,4,3), (8,13,3), (19,22,3), (26,29,6), (33,39,6)):
        box(1, y, left, right)
    for left, right in ((5,7), (14,18), (23,25), (30,32)):
        box(1, 1, left, right, 'X')
    # 初めは頭を当てて低く跳ぶ。次は天井の外へ出てから長く跳ぶ。
    box(7, 7, 0, 5)
    box(7, 7, 6, 9, 'X')
    box(7, 7, 10, 11)
    # 最後は高い床で踏み切りを選び天井の下から短く跳ぶ。
    box(10, 10, 26, 30)
    box(10, 10, 31, 35, 'X')
    # 通れない左上と右上は岩で埋める。星への入口は右の高い床から。
    box(8, HEIGHT, 0, 5)
    box(11, HEIGHT, 26, 39)
    box(9, 9, 20, 23)
    box(12, 12, 14, 17)
    box(15, 15, 6, 10)
    c.put(HEIGHT-4, 1, 'S')
    c.put(HEIGHT-7, 37, 'G')
    c.put(HEIGHT-16, 7, '*')
    return c.text()

def start_at(text, x, y):
    rows = [list(r) for r in text.replace('S', ' ').splitlines()]
    rows[len(rows)-1-y][x] = 'S'
    return '\n'.join(''.join(r) for r in rows)

def verify(text, name='1-7'):
    search.SLOW_MOVES = True
    check(name, text, wide=True, margin=True)
    each_needed(name, text, {
        'first roof': [(HEIGHT-7, 0, 5)],
        'first landing': [(r, 8, 13) for r in range(HEIGHT-3, HEIGHT)],
        'second landing': [(r, 19, 22) for r in range(HEIGHT-3, HEIGHT)],
        'high landing': [(r, 26, 29) for r in range(HEIGHT-6, HEIGHT)],
        'goal landing': [(r, 33, 39) for r in range(HEIGHT-6, HEIGHT)],
    })
    star_goal = text.replace('G', ' ').replace('*', 'G')
    each_needed(name+' star', star_goal, {
        'lower': [(HEIGHT-9, 20, 23)],
        'middle': [(HEIGHT-12, 14, 17)],
        'upper': [(HEIGHT-15, 6, 10)],
    })
    ways_needed(name, text, jump=True)
    window(name+' low jump', text, 2.0, 5.8,
           lambda p: p[0]>8 and abs(p[1]-3.9)<.15, 1.2)
    window(name+' long jump', start_at(text, 11, 4), 11.0, 14.8,
           lambda p: p[0]>19 and abs(p[1]-3.9)<.15, 1.0)
    window(name+' high jump', start_at(text, 20, 4), 20.0, 23.8,
           lambda p: p[0]>26 and abs(p[1]-6.9)<.15, .8)
    window(name+' last jump', start_at(text, 27, 7), 27.0, 30.8,
           lambda p: p[0]>33 and abs(p[1]-6.9)<.15, 1.0)
    # 星の途中で右端から跳ぶと届かずに下のトゲへ落ちる。
    used = [False]
    def wrong_star_jump(p):
        if p.gr and not used[0]:
            used[0] = True
            return -1, True
        return -1, False
    play(name+' star: jump before moving left', start_at(text, 23, 10),
         wrong_star_jump, expect='DEAD', maxt=2)

def main():
    parser = argparse.ArgumentParser(description='天井を使い分ける1-7を書き出して確かめる')
    parser.add_argument('out', nargs='?', default='Assets/Maps/World1')
    args = parser.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    text = write(args.out, '1-10', build())
    verify(text)
    finish()

if __name__ == '__main__':
    main()
