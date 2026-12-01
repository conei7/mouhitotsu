# 画面の記号の絵を作る。フォントに無い記号（↺ ⌂ ⚙ など）を、白い絵にして1枚に並べる。
# 使い方（プロジェクトのフォルダで）: python tools/ui/make_icons.py
# 書き出す先: Assets/Sprites/UiIcons.png（1つ 128 ピクセル四方、左から NAMES の順）
# 絵を文字の中に出すための設定は tools/ui/make_icon_sprites.cs が行う。
import math
from PIL import Image, ImageDraw

CELL = 128
SS = 4                     # 4倍の大きさで描いてから縮め、ふちをなめらかにする
NAMES = ['restart', 'home', 'gear', 'pause', 'door', 'overview']
W = 255


def canvas():
    img = Image.new('L', (CELL * SS, CELL * SS), 0)
    return img, ImageDraw.Draw(img)


def p(v):
    return v * SS


def restart():
    img, d = canvas()
    cx, cy, r, w = p(64), p(66), p(40), p(15)
    # 左上が切れた輪。てっぺんの端に矢じりを付ける
    start, end = -90, 200
    d.arc([cx - r, cy - r, cx + r, cy + r], start, end, fill=W, width=w)
    a = math.radians(start)
    tip = (cx + r * math.cos(a), cy + r * math.sin(a))
    # 矢じりは輪のてっぺんで、反時計回りの向き（左）へ向ける
    tangent = (math.sin(a), -math.cos(a))
    normal = (math.cos(a), math.sin(a))
    half, length = p(19), p(32)
    head = [
        (tip[0] + tangent[0] * length, tip[1] + tangent[1] * length),
        (tip[0] + normal[0] * half, tip[1] + normal[1] * half),
        (tip[0] - normal[0] * half, tip[1] - normal[1] * half),
    ]
    d.polygon(head, fill=W)
    return img


def home():
    img, d = canvas()
    d.polygon([(p(64), p(14)), (p(118), p(62)), (p(10), p(62))], fill=W)
    d.rectangle([p(26), p(58), p(102), p(114)], fill=W)
    d.rectangle([p(54), p(80), p(74), p(114)], fill=0)
    return img


def gear():
    img, d = canvas()
    cx, cy = p(64), p(64)
    teeth, outer, inner = 8, p(56), p(42)
    for i in range(teeth):
        a = 2 * math.pi * i / teeth
        half = math.pi / teeth * 0.55
        pts = []
        for ang, rad in ((a - half * 1.2, inner), (a - half * 0.8, outer), (a + half * 0.8, outer), (a + half * 1.2, inner)):
            pts.append((cx + rad * math.cos(ang), cy + rad * math.sin(ang)))
        d.polygon(pts, fill=W)
    d.ellipse([cx - inner, cy - inner, cx + inner, cy + inner], fill=W)
    hole = p(17)
    d.ellipse([cx - hole, cy - hole, cx + hole, cy + hole], fill=0)
    return img


def pause():
    img, d = canvas()
    d.rounded_rectangle([p(30), p(18), p(54), p(110)], radius=p(5), fill=W)
    d.rounded_rectangle([p(74), p(18), p(98), p(110)], radius=p(5), fill=W)
    return img


def door():
    img, d = canvas()
    d.rounded_rectangle([p(30), p(10), p(98), p(118)], radius=p(26), fill=W)
    d.rounded_rectangle([p(42), p(24), p(86), p(118)], radius=p(18), fill=0)
    d.ellipse([p(70), p(66), p(80), p(76)], fill=W)
    return img


def overview():
    img, d = canvas()
    w, l = p(13), p(36)
    for x0, y0, sx, sy in ((14, 14, 1, 1), (114, 14, -1, 1), (14, 114, 1, -1), (114, 114, -1, -1)):
        x, y = p(x0), p(y0)
        d.rectangle(sorted_box(x, y, x + sx * l, y + sy * w), fill=W)
        d.rectangle(sorted_box(x, y, x + sx * w, y + sy * l), fill=W)
    d.rectangle([p(48), p(48), p(80), p(80)], fill=W)
    return img


def sorted_box(x0, y0, x1, y1):
    return [min(x0, x1), min(y0, y1), max(x0, x1), max(y0, y1)]


def main():
    sheet = Image.new('RGBA', (CELL * len(NAMES), CELL), (255, 255, 255, 0))
    for i, name in enumerate(NAMES):
        alpha = globals()[name]().resize((CELL, CELL), Image.LANCZOS)
        cell = Image.new('RGBA', (CELL, CELL), (255, 255, 255, 0))
        cell.putalpha(alpha)
        sheet.paste(cell, (i * CELL, 0))
    sheet.save('Assets/Sprites/UiIcons.png')
    print('wrote Assets/Sprites/UiIcons.png', sheet.size)


if __name__ == '__main__':
    main()
