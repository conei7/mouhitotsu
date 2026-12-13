# チャットの AI（Gemini など）が文で返したワールド3の面を、contest.py で確かめられる節.py に直す。
# 手引きと返事の形は docs/design/チャットのAIに面を作らせる_2026-12-13.md にある。
# 使い方（プロジェクトのフォルダで）:
#   python tools/stage_check/chat_maps.py <貼った返事.md> <出すフォルダ>
# 出すフォルダの中に、1案ごとに <番号>/<ファイル名>.py を書く（同じ面の案が2つあれば 1/ と 2/ に分ける）。
# 確かめは次のとおり。通った案を1面1つ選び、1つのフォルダに集めてから contest.py check に渡す。
#   python tools/stage_check/contest.py try <出すフォルダ>/1/3-28.py
# 触れる順は自動探索の順を使う。AI が書いた「押す順」と違うときは、抜け道の疑いとして出す。
# 外して解ける仕掛けがあっても落とさない（外れを置いてよいため）。外して解けるものは出すだけにする。
import io, json, os, re, sys, tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, HERE)
sys.dont_write_bytecode = True
import search
search.SLOW_MOVES = True
from stage import World, P

ALLOWED = set('# SG*<>vX0123456789abcdefghijklmnopqrst')
HEAD = re.compile(r'^\s*(?:#+\s*|面\s*[:：]\s*)(3-\d+)\b')
FIELDS = ('気づく', '選ぶ', 'やる', '素直な手', '星', '押す順', '形')


def files_by_name():
    cat = json.load(io.open(os.path.join(ROOT, 'Assets', 'Maps', 'catalog.json'), encoding='utf-8'))
    return {s['name']: os.path.splitext(os.path.basename(s['file']))[0] for s in cat['worlds'][2]['stages']}


def sections(text):
    """「### 3-5」か「面: 3-5」で始まる節に分ける。``` の中の行は見出しにしない"""
    secs, cur, fence = [], None, False
    for line in text.replace('\r', '').split('\n'):
        m = None if fence else HEAD.match(line)
        if line.strip().startswith('```'):
            fence = not fence
        if m:
            cur = {'name': m.group(1), 'lines': []}
            secs.append(cur)
        elif cur is not None:
            cur['lines'].append(line)
    return secs


def parse(sec):
    notes, rows, inside = {}, [], False
    for line in sec['lines']:
        if line.strip().startswith('```'):
            if inside or rows:
                inside = False
                if rows:
                    break
            else:
                inside = True
            continue
        if inside:
            rows.append(line.replace('　', ' ').rstrip('\r'))
            continue
        m = re.match(r'^\s*[-*]?\s*(%s)\s*[:：]\s*(.*)$' % '|'.join(FIELDS), line)
        if m:
            notes[m.group(1)] = m.group(2).strip()
    while rows and not rows[0].strip():
        rows.pop(0)
    while rows and not rows[-1].strip():
        rows.pop()
    return notes, rows


def problems(rows):
    out = []
    if not rows:
        return ['マップが無い（``` で囲んでいない）']
    widths = sorted(set(len(r) for r in rows))
    if len(widths) > 1:
        out.append('行の長さがそろっていない（%s）' % ', '.join(map(str, widths)))
    bad = sorted(set(''.join(rows)) - ALLOWED)
    if bad:
        out.append('使えない文字 %s' % ' '.join(repr(c) for c in bad))
    flat = ''.join(rows)
    for c, want in (('S', 1), ('G', 1)):
        if flat.count(c) != want:
            out.append('%s が %d 個' % (c, flat.count(c)))
    if flat.count('*') > 1:
        out.append('星が %d 個' % flat.count('*'))
    if rows and (set(rows[0]) != {'#'} or set(rows[-1]) != {'#'} or any(r[:1] != '#' or r[-1:] != '#' for r in rows)):
        out.append('外枠が # で閉じていない')
    return out


def touched_order(text):
    """stagekit.order と同じ数え方で、自動探索の手順が触れた順を出す。解けなければ None"""
    path = os.path.join(tempfile.mkdtemp(prefix='chat-'), 'm.txt')
    io.open(path, 'w', encoding='utf-8').write(text)
    text = search.load(path)
    sol, _, _ = search.search(text)
    if sol is None:
        return None
    seq = []
    p = search.settle(P(World(text)))
    for act in sol:
        p = search.apply(p, act)
        for e in p.log:
            if e[0] in ('button', 'switch'):
                c = str(e[2])
                undo = e[0] == 'button' or not e[3]
                if seq and seq[-1] == c and undo:
                    seq.pop()
                else:
                    seq.append(c)
    return ' '.join(seq)


SECTION = '''# チャットの AI の案（{name}、ファイル {file}）。chat_maps.py が貼った返事から書いた。
{notes}
MAP = \'\'\'
{map}\'\'\'

stage('{file}', MAP, '{order}', each=False, wide={wide})
_n = len(stagekit.results)
stagekit.needed('{file}', MAPS['{file}'])      # 外して解ける仕掛けを出すだけ。外れを置いてよいので落とさない
del stagekit.results[_n:]
if '*' in MAP:
    star_needs('{file}', MAPS['{file}'])
'''


def main(src, out):
    names = files_by_name()
    count = {}
    for sec in sections(io.open(src, encoding='utf-8-sig').read()):
        notes, rows = parse(sec)
        name = sec['name']
        file = names.get(name)
        label = '%-5s' % name
        if file is None:
            print(label, '落とした: ワールド3にこの名前の面が無い')
            continue
        bad = problems(rows)
        if bad:
            print(label, '落とした:', '、'.join(bad))
            continue
        text = '\n'.join(rows)
        order = touched_order(text)
        if order is None:
            print(label, '落とした: 解けない')
            continue
        count[file] = count.get(file, 0) + 1
        folder = os.path.join(out, str(count[file]))
        os.makedirs(folder, exist_ok=True)
        h, w = len(rows), len(rows[0])
        body = SECTION.format(name=name, file=file, map=text, order=order, wide=w + h > 36,
                              notes='\n'.join('# %s: %s' % (k, notes[k]) for k in FIELDS if k in notes))
        py = os.path.join(folder, file + '.py')
        io.open(py, 'w', encoding='utf-8').write(body)
        said = notes.get('押す順', '').replace('、', ' ').replace(',', ' ').replace('→', ' ')
        said = ' '.join(said.split())
        hint = '' if not said or said == order else '  （AI の押す順は %s。違う順でも解ける）' % said
        print(label, '書いた: %s  %dx%d  探した順 %s%s' % (py, w, h, order or '-', hint))


if __name__ == '__main__':
    if len(sys.argv) != 3:
        sys.exit('使い方: python tools/stage_check/chat_maps.py <貼った返事.md> <出すフォルダ>')
    main(sys.argv[1], sys.argv[2])
