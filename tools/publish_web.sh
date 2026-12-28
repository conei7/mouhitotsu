#!/usr/bin/env bash
# ブラウザ版を GitHub Pages（gh-pages ブランチ）へ置く。先に WebGL ビルドを Builds/WebGL へ出しておく。
# 使い方（プロジェクトのフォルダで）: bash tools/publish_web.sh
set -e
ROOT="$(pwd)"
OUT="${TMPDIR:-/tmp}/mouhitotsu-pages"
git worktree remove --force "$OUT" 2>/dev/null || true
git fetch -q origin gh-pages
git worktree add -q -f "$OUT" origin/gh-pages --detach
cd "$OUT"
rm -rf Build TemplateData index.html editor review img
# ゲームのページとエディタは tools/web にある。ビルドが出す index.html は使わない
cp "$ROOT/tools/web/index.html" .
cp -r "$ROOT/tools/web/editor" .
cp -r "$ROOT/tools/web/review" .
cp -r "$ROOT/tools/web/img" .
mkdir Build
cp "$ROOT"/Builds/WebGL/Build/*.unityweb "$ROOT/Builds/WebGL/Build/WebGL.loader.js" Build/
touch .nojekyll
# ファイルの中身が変わったときだけ、読む先の名前を変える
V=$(cat Build/* | sha1sum | cut -c1-10)
sed -i "s/var BUILD = 'dev';/var BUILD = '$V';/" index.html
grep -q "var BUILD = '$V';" index.html
git add -A .
git commit -q -m "WebGL ビルド（$(git -C "$ROOT" rev-parse --short HEAD)）"
git push -q origin HEAD:gh-pages
cd "$ROOT"
git worktree remove --force "$OUT"
echo "published: https://conei7.github.io/mouhitotsu/  editor: https://conei7.github.io/mouhitotsu/editor/  review: https://mouhitotsu.conei7-finance.workers.dev/review/"
