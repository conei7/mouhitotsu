# 画面に出す文字を集めて Temp/font_chars.txt に書き出す。
# 文字を増やしたら、太字のフォント（NotoSansJP-SemiBold SDF）に無い字が細い別のフォントで出てしまう。
# 使い方（プロジェクトのフォルダで）:
#   python tools/font/collect_chars.py
#   C:/Dev/Unity/tools/umcp -i mouhitotsu code execute -f tools/font/add_missing_glyphs.cs
import io, re, glob, codecs

chars = set()


def add(text):
    for ch in text:
        if ord(ch) > 0x7f:
            chars.add(ch)


# シーン・プレハブ・データの文字（m_text と hint と name）
paths = (glob.glob('Assets/Scenes/*.unity') + glob.glob('Assets/Prefabs/**/*.prefab', recursive=True)
         + glob.glob('Assets/Resources/*.asset') + glob.glob('Assets/Resources/*.prefab'))
for path in paths:
    s = io.open(path, encoding='utf-8', errors='ignore').read()
    for m in re.finditer(r'(?:m_text|hint|name|hubName): (.*)', s):
        v = m.group(1).strip()
        if v.startswith('"'):
            try:
                v = codecs.decode(v.strip('"'), 'unicode_escape')
            except Exception:
                pass
        add(v)

# スクリプトの文字列（コメントの文字も入るが、多い分には困らない）
for path in glob.glob('Assets/Scripts/**/*.cs', recursive=True):
    s = io.open(path, encoding='utf-8', errors='ignore').read()
    for line in s.split('\n'):
        if '"' in line:
            add(line[line.index('"'):])

text = ''.join(sorted(chars))
io.open('Temp/font_chars.txt', 'w', encoding='utf-8').write(text)
print(len(chars), 'characters')
