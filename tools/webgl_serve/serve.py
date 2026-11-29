# WebGL ビルドを手元のブラウザで開くための小さなサーバー。
# 使い方: python tools/webgl_serve/serve.py [ビルドのフォルダ] [ポート]
#         既定は Builds/WebGL と 8765。http://localhost:8765 を開く。
#         ポートを書かなければ、環境変数 PORT があればそれを使う。
#
# Unity の WebGL ビルドは .gz で圧縮されている。Content-Encoding を付けて返さないと読み込めないので、
# python -m http.server の代わりにこれを使う。自分の PC からしか開けない（127.0.0.1 で待つ）。
import os, sys
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer

TYPES = {'.wasm': 'application/wasm', '.js': 'application/javascript', '.data': 'application/octet-stream'}


class Handler(SimpleHTTPRequestHandler):
    def end_headers(self):
        path = self.path.split('?')[0]
        if path.endswith('.gz') or path.endswith('.br'):
            self.send_header('Content-Encoding', 'gzip' if path.endswith('.gz') else 'br')
        # ビルドし直した後に古いファイルと新しいファイルが混ざると起動で止まる。毎回確かめ直させる
        self.send_header('Cache-Control', 'no-cache')
        super().end_headers()

    def guess_type(self, path):
        base = path[:-3] if path.endswith(('.gz', '.br')) else path
        return TYPES.get(os.path.splitext(base)[1], super().guess_type(base))


def main():
    folder = sys.argv[1] if len(sys.argv) > 1 else 'Builds/WebGL'
    port = int(sys.argv[2]) if len(sys.argv) > 2 else int(os.environ.get('PORT', 8765))
    if not os.path.isfile(os.path.join(folder, 'index.html')):
        raise SystemExit('index.html が無い: ' + os.path.abspath(folder))
    os.chdir(folder)
    print('http://localhost:%d  (%s)' % (port, os.getcwd()))
    ThreadingHTTPServer(('127.0.0.1', port), Handler).serve_forever()


if __name__ == '__main__':
    main()
