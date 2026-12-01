# ブラウザのページ

GitHub Pages（`gh-pages` ブランチ）に置くページの元。`bash tools/publish_web.sh` が WebGL ビルドと一緒に置く。

| 場所 | 置いた先 | 中身 |
|---|---|---|
| `index.html` | https://conei7.github.io/mouhitotsu/ | ゲームのページ |
| `editor/index.html` | https://conei7.github.io/mouhitotsu/editor/ | マップのエディタ |

## エディタ

仮の面を、作者が自分で直すためのもの。スマホと PC のどちらでも使える。

- 開くと、GitHub の `proto/surface-gravity` にある `Assets/Maps` を読む。
- マスを選んで塗る。指2本で動かす・拡大する。PC は右クリックで消す、ホイールで拡大する。
- 「遊ぶ」を押すと、同じページでその面がすぐ始まる。ビルドし直さなくてよい。
- 「…」の中で、面を足す・複製する・並べ替える・別のワールドへ移す・消す。
- 「名前とテーマ」で、その面のテーマとヒントを直す。
- 「保存」で GitHub へ commit する。変わったファイルだけを1つの commit にまとめる。
- 編集の途中の内容は、その端末のブラウザに下書きとして残る。閉じても続きから直せる。

### 保存に要るもの

エディタの「…」の中に、GitHub のトークンを一度入れる。トークンはそのブラウザにだけ残る。

1. GitHub の Settings を開く。Developer settings の Fine-grained tokens で作る。
2. Repository access は `conei7/mouhitotsu` だけにする。
3. Permissions の Contents を Read and write にする。

トークンを入れなくても、編集と試し遊びはできる。

### 保存した後

エディタが書き換えるのは `Assets/Maps` のテキストと `catalog.json` だけ。ゲームの本体には、次の手順で入る。

1. `git pull` する。
2. Unity のメニュー「Mouhitotsu/面の一覧を JSON から取り込む」を実行する。`StageCatalog.asset` が作り直される。
3. `python tools/stage_check/check_catalog.py` で、直した面が解けるかを確かめる。
4. WebGL をビルドして `bash tools/publish_web.sh` で置く。

置き直す前でも、最新のマップで通して遊べる。ゲームの URL に `?live=1` を付ける。

## ゲームのページ

- 画面に合わせて 16:9 で表示する。
- スマホやタブレットでは、画面上のボタンを出す。PC で試すときは URL に `?touch=1` を付ける。
- `?live=1` を付けると、GitHub にある最新のマップを読んでから始める。
- ほかのページから `postMessage` で面を受け取る。形は `index.html` の初めに書いてある。

## 手元で開く

```
cp tools/web/index.html Builds/WebGL/index.html
mkdir -p Builds/WebGL/editor && cp tools/web/editor/index.html Builds/WebGL/editor/
python tools/webgl_serve/serve.py Builds/WebGL
```

`http://localhost:8765/editor/` を開く。マップは GitHub から読むので、push していない変更は出ない。
