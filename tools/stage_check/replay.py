# 自動探索が見つけた手順を、Editor の自動操作が読める形で書き出す。
# 壁や天井を歩く面は、床の高さと x だけでは道すじを書けない。探索の手順をそのまま再生して確かめる。
#
# 1行が1面。「面の名前;手;手;...」。手は「種類,向き,前のx,前のy,後のx,後のy,待つ秒数」。
#   w  歩く（向きは画面の左右。後の場所を過ぎるまで歩く。足場を出たら着地まで待つ）
#   j  真上へ跳ぶ    jw  歩きながら跳ぶ    d  斜めに跳ぶ（無重力）
#   sw ゆっくり歩く（Shift）    sjw ゆっくり歩きながら跳ぶ。search.SLOW_MOVES が True のときだけ出る
# 待つ秒数は、スイッチやボタンを続けて踏めない時間が過ぎるのを待ったぶん。
# 8つめは、計算でその手を始めた秒（無くてもよい）。replay.cs はこれより先に進まない。
import io, os, sys
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import search, stage
from stage import World, P


def steps(text):
    # トゲを太らせて探した手順を先に使う。ぎりぎりを通る手順は、Editor で0.1マスずれただけで当たる
    # 歩けば済む所は歩く手順にする（search.plain）。人の遊び方に近く、角の扱いの違いにも当たりにくい
    thin = stage.SPIKE_HALF
    stage.SPIKE_HALF = 0.45
    sol = search.plain(text)
    if sol is None:
        sol, _, _ = search.search(text)
    stage.SPIKE_HALF = thin
    if sol is None:
        sol = search.plain(text)
    if sol is None:
        sol, _, _ = search.search(text)
    if sol is None:
        return None
    p = search.settle(P(World(text)))
    out = []
    for kind, v in sol:
        q = search.apply(p, (kind, v))
        code = {'walk': 'w', 'jump': 'j', 'jumpwalk': 'jw', 'diag': 'd', 'swalk': 'sw', 'sjump': 'sjw'}[kind]
        out.append('%s,%d,%.3f,%.3f,%.3f,%.3f,%.2f,%.3f' % (code, v, p.pos[0], p.pos[1], q.pos[0], q.pos[1], getattr(q, 'waited', 0.0), p.t))
        p = q
    return out


def export(maps, path):
    lines = []
    for name, text in maps.items():
        s = steps(text)
        if s is not None:
            lines.append(name + ';' + ';'.join(s))
    io.open(path, 'w', newline=chr(10)).write(chr(10).join(lines) + chr(10))
    print('replay: wrote %d stages to %s' % (len(lines), path))


if __name__ == '__main__':
    # 使い方: python tools/stage_check/replay.py <書き出すファイル> <マップ.txt> [...]
    maps = {}
    for f in sys.argv[2:]:
        maps[os.path.splitext(os.path.basename(f))[0]] = search.load(f)
    export(maps, sys.argv[1])
