# ブラウザのページ

GitHub Pages（`gh-pages` ブランチ）に置くページの元。`bash tools/publish_web.sh` が WebGL ビルドと一緒に置く。

| 場所 | 置いた先 | 中身 |
|---|---|---|
| `index.html` | https://conei7.github.io/mouhitotsu/ | ゲームのページ |
| `editor/index.html` | https://conei7.github.io/mouhitotsu/editor/ | マップのエディタ |

## エディタ

仮の面を、作者が自分で直すためのもの。スマホと PC のどちらでも使える。
ゲームのタイトルの「マップエディタ」を押しても開く。

- 家のサーバーか公開の URL で遊んでいるときは、同じ場所のエディタへ移る。
- それ以外（GitHub Pages、Project Hub、Windows 版）では、公開の URL のエディタを開く。
- エディタの「遊ぶ」の中で押したときは、編集の画面へ戻る。

- マスを選んで塗る。指2本で動かす・拡大する。
- 「星」は取らなくてもクリアできる星（`*`）。全部取ってゴールすると、その面は「星も取った」になる。決めたことは `docs/decisions/2026-12-02-取らなくてもよい星.md`。
- 面の大きさは決めない。面の外へ塗ると、そこまで広がる。外側の空いた行と列は、塗り終えたときに詰める。
- 外側の1周が閉じていないと、上の行に「外側を壁かトゲで閉じてください」と出る。トゲと落下は触れたら終わりなので、壁と同じく閉じていると数える。箱はトゲをすり抜けて外へ落ちる。
- PC は右クリックで消す。マウスのホイールで拡大する。
- ノートパソコンのパッドは2本指で滑らせて動かし、つまんで拡大する。2本指で軽く叩くと消す。
- Space を押しながらドラッグしても動かせる。
- 「遊ぶ」を押すと、同じページでその面がすぐ始まる。ビルドし直さなくてよい。
- 「…」の中で、面を足す・複製する・並べ替える・別のワールドへ移す・消す。
- 面のテーマとヒントはエディタでは直さない。`catalog.json` に残っていて、保存してもそのまま残る。
- ヒントには言葉を使わない。キーは `[ ]` で囲み、絵は `{restart}` の形で書く（例: `[Space] ↑`）。
- 編集の途中の内容は、その端末のブラウザに下書きとして残る。閉じても続きから直せる。
- ほかの端末やこちらの `push` が先に保存していても、直しかけは捨てない。サーバーの新しい内容と合わせてから保存する。
  - 手元で直していないマップと項目は、サーバーのものにする。両方で直したマップは手元を残す。サーバーの前の内容は `history` に残る。
  - 手元で並べ替えていなければ、並びもサーバーのものにする。
  - 「読み直す」も、直しかけがあれば合わせるだけにする。直しかけを捨てるのは「この端末の下書きを捨てる」だけ。
- ぶつかって断った保存の中身も、サーバーの `rejected` に残す（新しい50件）。

エディタは2か所に置いてあり、開いた場所で保存先が変わる。

| 開く場所 | 読む先と保存先 | 要るもの |
|---|---|---|
| 家のサーバー（ふだん使うほう） | サーバーにあるマップ | なし |
| 公開の URL（外から使うほう） | 同じく家のサーバー | 家の Wi-Fi で一度ボタンを押す |
| GitHub Pages | GitHub の `proto/surface-gravity` | GitHub のトークン |

### 家のサーバー

家の Orange Pi で `server/server.py` が動いている。ゲームとエディタのページを配り、保存を受け取る。

- 家の Wi-Fi と Tailscale の中からは、そのまま保存できる。
- 外からは https://mouhitotsu.conei7-finance.workers.dev/editor/ で開く。Cloudflare の Worker（`server/worker.mjs`）が受ける。
- 外からも、登録なしでそのまま保存できる。サーバーの環境変数 `REMOTE_SAVE=open` がこの設定にしている。
- 直したら自動でサーバーに入る。手を止めて2秒たつと送り、直し続けていても10秒ごとに送る。「保存」を押せば、すぐ送る。
- 自動で送るのは家のサーバーで開いたときだけ。GitHub Pages のエディタは保存のたびに commit が増えるので、自動では送らない。
- 前の内容は `history` に残るので、書き換えられても戻せる。
- 外からの保存は1時間に600回まで受ける。
- サーバーから開いたゲームは、いつもサーバーにあるマップで始まる。保存した面を通しで遊べる。
- ページそのものは GitHub Pages から取ってきて配る。`publish_web.sh` で置き直せば、サーバーの側も新しくなる。

外からの保存を合言葉で守る形も残してある。`REMOTE_SAVE` を外すと、こちらに戻る。

- 外から保存できるのは、合言葉を持った端末だけになる。読むのと遊ぶのは誰でもできる。
- 合言葉は入力しない。家の Wi-Fi で、エディタの「…」にある「この端末を外でも使えるようにする」を押す。公開の URL で開いたエディタにもこのボタンが出る。
- 押すと家のサーバーのエディタを一度通って公開のエディタへ戻り、合言葉がその端末のブラウザに残る。端末ごとに一度だけ行う。
- 外で保存できなかった分は端末に残る。登録して公開のエディタへ戻ったときに送る。
- 家のサーバーの場所は、サーバーの環境変数 `HOME_ORIGIN` を `/api/health` が返す。公開のエディタはそれを見てボタンの行き先にする。

サーバーの場所は `tools/web/sbc_host.txt` に書く。このファイルは Git に入れない。
サーバーの置き方は PC の `sbc-ops` フォルダにある。`apps/mouhitotsu.json` と `OPERATIONS.md` を読む。

### 保存された面を本体に入れる

作者が保存した面は、次の手順でゲームの本体に入る。

1. `python tools/web/sbc_sync.py pull` を実行する。サーバーの内容が `Assets/Maps` へ写る。
2. Unity で「Mouhitotsu/面の一覧を JSON から取り込む」を実行する。`StageCatalog.asset` が作り直される。
3. `python tools/stage_check/check_catalog.py` で、直した面が解けるかを確かめる。
4. commit する。WebGL をビルドして `bash tools/publish_web.sh` で置く。

こちらでマップを直したら、先に `pull` する。その後に `python tools/web/sbc_sync.py push` で送る。
取り込んでいない保存がサーバーにあると、`push` は止まる。
`pull` は手元で直してまだ送っていない面を上書きせず、そのまま残す。
同じ面が手元とサーバーの両方で直されていたら、`pull` は止まる。どちらを残すかを作者に聞く。

### GitHub Pages のエディタ

家のサーバーが止まっているときの代わりに使う。エディタの「…」の中に、GitHub のトークンを一度入れる。

1. GitHub の Settings を開く。Developer settings の Fine-grained tokens で作る。
2. Repository access は `conei7/mouhitotsu` だけにする。
3. Permissions の Contents を Read and write にする。

保存は commit になる。その後は `git pull` して、上の手順の2から進める。
家のサーバーとは別の場所に入るので、両方で直したときは `pull` と `push` で合わせる。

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

保存サーバーも手元で試すときは、もう1つ動かす。`http://localhost:8769/editor/` を開く。

```
DATA_DIR=/tmp/gpp-data UPSTREAM=http://localhost:8765 PORT=8769 python tools/web/server/server.py
```
