# 作者がブラウザの批評の表（tools/web/review）で入れた中身を、家のサーバーから読む。
# docs/design/面の批評シート.md の表の右の5列（マップ・星・難しさ・似てる・ひとこと）へ書き写す。
# 使い方（プロジェクトのフォルダで）:
#   python tools/web/review_sheet.py          入れた中身を出して、シートへ書き写す
#   python tools/web/review_sheet.py --show   出すだけ。シートは変えない
# シートに行が無い面（ワールド1など）は、出すだけで書き写さない。
import io
import json
import os
import re
import sys
import urllib.request

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import sbc_sync  # noqa: E402

SHEET = 'docs/design/面の批評シート.md'
GRADE = {'bad': '★', 'fix': '★★', 'ok': '★★★', 'good': '★★★★'}
# ★3つのページのまま、新しい4段階の数で付けた点を読み直す。理由は review/store.js の rescale
SINCE, SHIFT = '2026-12-25T17:17:00', {'ok': 'fix', 'good': 'ok'}
DIFFICULTY = {'easy': 'やさしい', 'just': 'ちょうど', 'hard': 'むずかしい'}


def fetch():
    with urllib.request.urlopen(sbc_sync.host() + '/api/maps', timeout=30) as r:
        d = json.loads(r.read().decode('utf-8'))
    catalog = json.loads(d['files']['catalog.json'])
    stages = json.loads(d['files'].get('review.json') or '{}').get('stages', {})
    for e in stages.values():
        if e.get('scale') != 4 and e.get('at', '') >= SINCE:
            for k in ('overall', 'star'):
                e[k] = SHIFT.get(e.get(k), e.get(k))
            e['scale'] = 4
    names = {}
    for w in catalog['worlds']:
        for s in w['stages']:
            names[s['id']] = s['name']
    return names, stages


def cell(text):
    return re.sub(r'\s+', ' ', str(text or '')).replace('|', '／').strip()


def columns(e):
    return [GRADE.get(e.get('overall'), ''), GRADE.get(e.get('star'), ''), DIFFICULTY.get(e.get('difficulty'), ''),
            cell(e.get('similar')), cell(e.get('say'))]


def main():
    names, stages = fetch()
    order = {sid: i for i, sid in enumerate(names)}
    by_name = {}
    for sid in sorted(stages, key=lambda k: order.get(k, 9999)):
        e = stages[sid]
        name = names.get(sid, sid)
        by_name[name] = columns(e)
        print('%-6s %s  %s' % (name, ' '.join(c or '-' for c in by_name[name][:4]), by_name[name][4]))
    if not stages:
        print('まだ何も入っていない')
    if '--show' in sys.argv:
        return

    text = io.open(SHEET, encoding='utf-8').read()
    written, out = set(), []
    for line in text.split('\n'):
        m = re.match(r'^\| (\d-\d+)(（扉なし）)? \|', line)
        cols = line.split('|')
        # | 面 | テーマ | 跳ぶ | 戻り | 寄り道 | マップ | 星 | 難しさ | 似てる | ひとこと |
        if m and len(cols) == 12 and m.group(1) in by_name:
            cols[6:11] = [' %s ' % c if c else '  ' for c in by_name[m.group(1)]]
            line = '|'.join(cols)
            written.add(m.group(1))
        out.append(line)
    io.open(SHEET, 'w', encoding='utf-8', newline='\n').write('\n'.join(out))
    left = [n for n in by_name if n not in written]
    print('シートに書いた: %d 面' % len(written) + ('。行が無いので書かなかった: ' + ' '.join(left) if left else ''))


if __name__ == '__main__':
    main()
