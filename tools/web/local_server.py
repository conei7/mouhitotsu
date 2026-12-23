# 家のサーバー（tools/web/server/server.py）を手元で動かして、ページを確かめる。
# ゲーム・エディタ・批評の表を、保存も含めて家のサーバーと同じ形で開ける。家のサーバーには触らない。
# 使い方（プロジェクトのフォルダで）: python tools/web/local_server.py [ポート]
#   .claude/launch.json の web-local で、アプリ内のブラウザに開く。
# ページは tools/web と Builds/WebGL から写す。保存は Library/web_local/data に入る。
# マップは初めの1回だけ Assets/Maps から写す。写し直すときは Library/web_local/data を消す。
import os
import shutil
import subprocess
import sys
import time

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
WORK = os.path.join(ROOT, 'Library', 'web_local')
PAGES = os.path.join(WORK, 'pages')
DATA = os.path.join(WORK, 'data')


def copy_pages():
    shutil.rmtree(PAGES, ignore_errors=True)
    os.makedirs(PAGES)
    web = os.path.join(ROOT, 'tools', 'web')
    shutil.copy(os.path.join(web, 'index.html'), PAGES)
    for d in ('editor', 'review', 'img'):
        shutil.copytree(os.path.join(web, d), os.path.join(PAGES, d))
    shutil.copytree(os.path.join(ROOT, 'Builds', 'WebGL', 'Build'), os.path.join(PAGES, 'Build'),
                    ignore=shutil.ignore_patterns('*.gz'))


def copy_maps():
    maps = os.path.join(DATA, 'maps')
    if os.path.exists(maps):
        return
    sys.path.insert(0, os.path.join(ROOT, 'tools', 'web'))
    os.chdir(ROOT)
    import sbc_sync
    for name, text in sbc_sync.local().items():
        path = os.path.join(maps, name)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, 'w', encoding='utf-8', newline='\n') as f:
            f.write(sbc_sync.norm(text) + '\n')


def main():
    port = int(sys.argv[1]) if len(sys.argv) > 1 else int(os.environ.get('PORT', 8795))
    copy_pages()
    copy_maps()
    static = subprocess.Popen([sys.executable, '-u', os.path.join(ROOT, 'tools', 'webgl_serve', 'serve.py'), PAGES, str(port + 1)])
    time.sleep(1)
    env = dict(os.environ, DATA_DIR=DATA, CACHE_DIR=os.path.join(WORK, 'cache'), UPSTREAM='http://127.0.0.1:%d' % (port + 1), PORT=str(port))
    shutil.rmtree(os.path.join(WORK, 'cache'), ignore_errors=True)
    print('http://localhost:%d/  editor/  review/' % port, flush=True)
    try:
        subprocess.call([sys.executable, '-u', os.path.join(ROOT, 'tools', 'web', 'server', 'server.py')], env=env)
    finally:
        static.terminate()


if __name__ == '__main__':
    main()
