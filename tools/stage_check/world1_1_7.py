# 画面の1-7（World1/1-10.txt）。天井を使って跳び過ぎを止める。
# 低い天井の下から跳ぶと軌道が低くなりトゲの下をくぐれる。
# 星は天井のない所で高く跳んで取る。移動の仕組みと調整値は変えない。
import argparse
from pathlib import Path

import search
from stagekit import Canvas, check, each_needed, finish, ways_needed, window, write

WIDTH = 20
HEIGHT = 10
THEME = '天井に頭を当てて低く跳ぶ。星は天井のない所で高く跳ぶ'

def build():
    c = Canvas(WIDTH, HEIGHT)
    # 初めの床と渡った先の床。間は3マスの穴。
    c.box(HEIGHT - 3, HEIGHT - 1, 0, 4)
    c.box(HEIGHT - 3, HEIGHT - 1, 8, 19)
    c.span(HEIGHT - 1, 5, 7, 'X')
    # 安全な天井と続くトゲ。端まで歩いてから跳ぶと天井を外れて当たる。
    c.span(HEIGHT - 7, 0, 5)
    c.span(HEIGHT - 7, 6, 12, 'X')
    # 星を取る足場は自由に跳べる場所に置く。下を歩けば星なしでクリアできる。
    c.span(HEIGHT - 6, 16, 19)
    c.put(HEIGHT - 4, 1, 'S')
    c.put(HEIGHT - 4, 18, 'G')
    c.put(HEIGHT - 8, 18, '*')
    return c.text()

def verify(text, name='1-7'):
    search.SLOW_MOVES = True
    check(name, text, margin=True)
    # Shiftも許したまま天井を取り除く。普通の高い跳びでは解けないことを確かめる。
    each_needed(name, text, {
        'ceiling': [(HEIGHT - 7, 0, 5)],
    })
    star_goal = text.replace('G', ' ').replace('*', 'G')
    each_needed(name + ' star', star_goal, {'star ledge': [(HEIGHT - 6, 16, 19)]})
    ways_needed(name, text, jump=True)
    window(name + ' takeoff', text, 2.0, 5.8,
           lambda p: p[0] > 8 and abs(p[1] - 3.9) < 0.15, 1.2)

def main():
    parser = argparse.ArgumentParser(description='天井で跳び方を変える1-7を書き出して確かめる')
    parser.add_argument('out', nargs='?', default='Assets/Maps/World1')
    args = parser.parse_args()
    Path(args.out).mkdir(parents=True, exist_ok=True)
    text = write(args.out, '1-10', build())
    verify(text)
    finish()

if __name__ == '__main__':
    main()
