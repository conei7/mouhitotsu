# G(ravity)++（もうひとつ）で作業するときのメモ

共通の方針は `C:/Dev/Unity/CLAUDE.md` に従う。ここにはこのプロジェクトだけの事実を書く。

## 環境

- Unity 2022.3.62f3、Built-in Render Pipeline。Unity 6 専用の API やパッケージは使わない。
- 入力は旧 `Input` クラスを直接読んでいる。
- MCP for Unity v10.3.0 を入れてある。Editor は `C:/Dev/Unity/tools` の `umcp -i mouhitotsu ...` で操作する。
- プロジェクトは `Active/` にあるので、`unity-open` にはフルパスを渡す。
- `unity-close` は `Active/` の Editor を見つけない。閉じるときは `umcp -i mouhitotsu editor menu "File/Exit"` を使う。先に未保存が無いことを見る。
- このコマンドは Editor が閉じても返事を返さない。閉じたかどうかは Unity のプロセスで見る。`code execute` の `EditorApplication.Exit` は umcp に止められる。

## どこに何があるか

- 仕様: `SPECIFICATION.md`。決めた理由: `docs/decisions`。
- 移動の計算: `Assets/Scripts/Movement/SurfaceMotor.cs`。テスト: `Assets/Tests/EditMode`。
- 調整値: `Assets/Resources/GameTuning.asset`。配色: `Assets/Resources/VisualTheme.asset`。
- ステージの並び: `Assets/Resources/StageCatalog.asset`。マップ: `Assets/Maps`。
- ワールドは5つにまとめる（2026-12-06 に決めた）。1 何もなし・2 重力・3 重力＋ボタン・4 重力＋ボタン＋箱・5 無重力＋全部。
  元は前の 1・2・6・7・8。2026-12-06 に番号を付け替えた。前のワールド4（ボタンだけ）は `Assets/Maps/Unused/World4` に残し、並びから外した。
  表は `SPECIFICATION.md` の「ワールドの並び」。前の版のクリアの記録は、起動したときに `SaveMigration.cs` が新しい ID へ移す。
- マップ: `Assets/Maps/World<番号>`。面は `1-3.txt` の形、マップ部屋は `hub.txt`。扉は `Assets/Prefabs/StageDoor.prefab`。
- ワールド2〜5の後ろにある扉の無い面は、作者が間引く前の候補。関所・クリア・星の数に入らない。扉の数はマップ部屋の `D` の数で決まる。理由は `docs/decisions/2026-12-08-扉の無い候補の面.md`。
- 面ごとのテーマ: `docs/design/面ごとのテーマ.md`。面を直すときの基準。`tools/stage_check/themes.py` が書く。
- 作者の面の批評は、ブラウザの表（`tools/web/review`）で家のサーバーに入る。公開の URL の `/review/` で開く。
  `python tools/web/review_sheet.py` で `docs/design/面の批評シート.md` へ写す。理由は `docs/decisions/2026-12-11-面の一覧と批評の表.md`。
- 取らなくてもよい星（マップの `*`）: `docs/decisions/2026-12-02-取らなくてもよい星.md`。
- 面の一覧: `Assets/Maps/catalog.json`。ブラウザのエディタ（`tools/web/editor`）が読み書きする。使い方は `tools/web/README.md`。
- マップを作るスクリプトは `tools/stage_check` にあり、名前がワールドの番号で始まる。
  面ごとの考えと番号の変わり方は `docs/decisions/2026-11-30-面の並べ直しと広い面.md` にある。
  ワールド1は `world1.py` と `hub_world1.py`。ワールド2は `world2.py` と `hub_world2.py`。
  ワールド3は `world3.py` と `hub_world3.py`。ワールド5は `world5.py` と `hub_world5.py`。共通の部品は `stagekit.py`。
  ワールド4は `world4.py`、`world4_7to10.py`、`hub_world4.py`。`world4.py` は 4-1〜4-6・4-11〜4-30 を書く。
  ファイルの番号は足した順で、画面の番号は遊ぶ順。2026-12-07 に AI の面を途中へ入れたため、ワールド2〜5で違う。対応は `catalog.json` の `name` と `file`。
  ワールド2は 2026-12-11 に7面を作り直し、ファイル 2-23〜2-29 にした。前のファイルは並びから外して残した。2-30〜2-32 は扉の無い候補。
  ワールド3〜5は 2026-12-12 に4面ずつ作り直し、ファイル 3-27〜3-30・4-27〜4-30・5-30〜5-33 にした。前のファイルは並びから外して残した。
  AI が作った面の候補は `tools/stage_check/candidates` にある。判定は `docs/design/面の候補.md`。
  同じ面の作り直しをいくつかの AI に頼んで比べる流れは `docs/design/作り直しを比べる.md`。道具は `tools/stage_check/contest.py`。
  外したワールド4の面は `unused_world4.py` と `unused_hub_world4.py` が書く。
- 画面に言葉を出さない。番号・記号・キーの絵で見せ、記号にしにくい所だけ英語の1語にする。共通の「UI は日本語」より優先する。
- 書き方は `Assets/Scripts/UI/UiText.cs`。理由と置き換えの表は `docs/decisions/2026-12-02-画面に言葉を出さない.md`。
- 画面の文字のフォント: `Assets/Fonts/NotoSansJP-SemiBold SDF.asset`。入っている字だけを持つ。
- ボタン・窓・つまみの見た目は `UiPolish.cs` でそろえる。メニューは「Mouhitotsu/UI の見た目を整える」。ボタンや場面を足したら実行し直す。
- 画面に出す文字を増やしたら `tools/font` の2つを順に実行して、足りない字を足す。足さないと細い別の字で出る。

## 守ること

- 作者に確認を求めずに進める。2026-12-03 に「いちいち聞くな」と言われた。
  確かめ終えた変更は聞かずに commit して push する。commit は対象のパスを指定する。
  ゲームを変えたら、聞かずに WebGL をビルドして公開する。作者は公開版で遊んで確かめる（2026-12-06 に言われた）。
  聞くのは2つだけ。作者の面やデータを消すか上書きするときと、どちらにするかを作者が決めるとき。
- 以前のステージ（`Assets/Maps` 直下と `Assets/Data/Maps`）は消さない。
- 空中操作は入れない。無重力でも同じ。
- ステージを足すときは、先に `tools/stage_check` で解けることと抜け道がないことを確かめる。
- マップは `tools/stage_check` のスクリプトが書き出す。マップを直すときはスクリプトのほうを直す。
- ワールド1で作者がエディタで直した面（`catalog.json` の `edited`）は、スクリプトで上書きしない。こちらで勝手に直さない。
- 作者の保存は家のサーバーに入る。エディタは直したら自動で保存するので、直しかけの面も入っている。`python tools/web/sbc_sync.py pull` で `Assets/Maps` へ写す。
- 写したら Editor のメニュー「Mouhitotsu/面の一覧を JSON から取り込む」を実行する。
- こちらでマップを直したら `pull` する。その後に `python tools/web/sbc_sync.py push` で送る。送らないと作者のエディタに出ない。
- `pull` をすると、こちらで書き換えたマップもサーバーの中身で上書きされる。`pull` の後にスクリプトで書き直してから `push` する。
- 作者が直している間はサーバーの版が数秒ごとに進み、`push` が止まる。書き直したファイルを取っておき、`pull` の直後に戻して `push` する。
- 作者がエディタで直している最中に `push` すると、作者の保存とぶつかる。エディタは合わせて保存し直すが、作者が直していると言っている間は送らずに待つ。
- 2026-12-02 に、こちらの `push` とぶつかった作者の編集が消えた。そのときのエディタは「読み直す」を案内していた。今は合わせて保存する。
- 作者にトークンや鍵を作らせない。保存の仕組みは作者の手間が要らない形にする。
- 直した面は `python tools/stage_check/check_catalog.py` で確かめる。解けない面は直さずに、どこで詰まるかを伝える。
- 作者が批評を入れた面の形や星を変えたら、ブラウザの批評の表からその面の批評を消す。前の批評は `面の批評シート.md` の最後へ移す（2026-12-12 に作者から言われた）。
- ワールド1の面を作るのは作者。こちらは仮の面とテーマを出し、仕組みと確認を受け持つ。
- ワールド2以降は、こちらの判断で自由に作り直してよい（2026-12-07 に作者から言われた。`docs/decisions/2026-12-07-ワールド2以降は自由に直す.md`）。
  作者がエディタで触った面も含む。作者の批評を待たずに作り直してよく、並びから外してよい（2026-12-09 に強く念を押された）。
- `StageCatalog.asset` はワールドごとに面を持つ。面を足すときは Editor のスクリプトで足す（YAML を手で書かない）。
- `SurfaceMotor.cs` を変えたら EditMode テストを通す。`tools/stage_check/stage.py` も同じ動きに直す。
- 一画面の面は幅と高さの合計を36マスまでにする。超えるとカメラがプレイヤーを追う。マップ部屋は広げてよい（2026-12-09）。
- 広い面は36マスを超えるように作る。`stagekit.Canvas` で組み、`check` に `wide=True` を渡す。箱を使う面は広くしない。
- 面ごとに形を変える（横・縦・下り・往復・二重の通路・輪）。一画面に収めることを目標にしない。同じ考えの面を2つ作らない。
- 面には「素直な手が失敗する所」を1つ以上入れる。道が1本で答えが1つの面は作らない。
- 何にも使わない空間を面に残さない。道・選ぶ所・わな・星のどれにも使わない余白は削る（2026-12-09 に作者から言われた）。
- 面を組む前に、プレイヤーが気づくこと・選ぶこと・やることを1文ずつ書く。テーマを仕組みの説明にしない。
- 要るスイッチやボタンを、S からゴールへ歩くだけで踏む所に置かない。道の上のスイッチは外れにする。
- トゲが必ず要るわけではない。やられる所の無いパズルの面もよい。やられる所と迷う所が無く、順に押せばクリアできる面だけを直す（2026-12-09 に作者から言われた）。
  ワールド2の後半は例外で、パズルを主にする。作者の判断で、理由は `docs/decisions/2026-12-06-ワールド2の後半をパズルにする.md`。
- トゲは床に敷くだけにしない。天井・上下の窓・足場の端・面の周りに置いて、跳ぶ線を決める。
- 同じ形の危険を1面に2〜3回出し、少しずつ厳しくする。間隔はそろえる。
- 星はワールド1を除いてこちらで置く。場所は `tools/stage_check/stars.py`。決め方は `docs/decisions/2026-12-07-星をこちらで置く.md`。
- 星はその面でさせたいことを、ゴールより難しくさせるために置く。面の仕掛けを使わずに取れる星は置かない。寄り道の秒数は二の次（2026-12-09）。
- 抜け道を1マスの足し物でふさがない。形を組み直して防ぐ。
- 仮の面は `python tools/stage_check/feel.py` に通す。目安は作者のワールド1の値で、先頭に書いてある。
- 置いた足場は `stagekit.each_needed` で1つずつ外して確かめる。外しても解ける足場は置かない。
- 1-4 より後ろの面は `search.SLOW_MOVES = True` で探す。ゆっくり歩く手で抜けられる所を見逃さない。
- 段を3マスおきに重ねた所では、上の段の下で跳ぶと頭を打つ。横へ跳ぶ所の上には段を置かない。
- どの扉の前からでも初めの場所へ戻れるマップ部屋にする。`hub_doors.returns` で確かめる。
- どの扉の前からでも、ほかの全部の扉へ行けるマップ部屋にする。`hub_doors.tour` で確かめる。
  面から戻ると、入る前のスイッチの状態のまま立つ。順に進んだときの状態で戻れば先の扉へ行けることを、`hub_doors.remembered` に `route` を渡して確かめる。
- 歩くだけでは後の扉へ行けないことと、R の後に跳ぶだけでは後の扉へ行けないことを `hub_doors.steps` で確かめる。
- 次のワールドへの扉（N）は、関所（`=`）で囲むかふさぐ。面を半分クリアすると消える。
  閉じている間は N へ届かず、開くと届くことを `hub_doors.gate` で確かめる。ほかの確かめは `hub_doors.opened` の部屋で行う。
- マップ部屋の扉どうしを、同じ足場の横歩きだけで行き来させない。次の扉へはそのワールドの仕掛けを使って行かせる（2026-12-09）。
- マップ部屋は同じ形の区画を並べない。マンションのように扉を区画に1つずつ入れると、手間が増えるだけで面白くない。地形を変え、扉の間を動くこと自体を遊びにする（2026-12-09 に作者から言われた）。
- マップ部屋の扉は、名前が重ならない間隔で置く。同じ段は2マス以上、ワールドの扉とは3マス以上。`hub_doors.spacing` で確かめる。
- マップ部屋の床のまん中に重力スイッチを置かない。通るたびに切り替わる。壁のつけ根に置くか、宙に浮かせる。
- 奥行き2マス以下の段を足場にしない。跳ぶと通り過ぎて乗れない。
- 渡らせたくない床の切れ目は8マス空ける。6マスだと向こうのふちに足が掛かる。
- 幅1マスの穴へ入らせない。跳んでも歩いても入れない。入れるのは無重力で、穴の真向かいからまっすぐ跳んだときだけ。
- 無重力の角では回り込まずに放り出される（2026-12-03 から）。重力があるときの角は、側面が立てる面なら回り込む。
- 立っている足場が全部トゲにおおわれた面だけのときは、やられる（2026-12-13 から）。理由は `docs/decisions/2026-12-13-トゲにおおわれた面に立つとやられる.md`。
  斜めの重力のとき、壁のトゲの切れ目は跳び越えて上れても下りられない。帰り道の壁には切れ目を置かない。
- ワールドの番号を変えるときは、Editor の `AssetDatabase.MoveAsset` でフォルダと面を移す。スクリプトの名前と中の番号も合わせる。
- `SETUP_GUIDE.md` と `EDITOR_PLAN.md` は作り直す前の内容。参考にしない。

## 実機で確かめるとき

- TitleScene から再生する。`StageDatabase` と `GameManager` が TitleScene にあるため。
- キーボードなしで操作するには `CharacterBase.SetAutomation(move)` を使う。ジャンプは `AutomationJump(diagonal)`。
- 面を通しで確かめる自動操作は `tools/stage_check/editor` にある。使い方は `tools/stage_check/README.md`。
- 新しい面をまとめて通すときは `sure_replay.py` で手順を書き、`stage_replay.sh` で再生する。手順が見つからない面は実機で通らないことが多い。
- マップ部屋の全部の扉に入れるかは `bash tools/stage_check/hub_replay.sh <ワールド> <扉の番号...>` で確かめる。
- 面に入った直後は、跳ぶ入力の通らないことがある。自動操作の側で、跳べなかったらやり直している。
- 面をクリアするとマップ部屋へ移る。場面が切り替わっている間は `GoToStage` が効かないので、続けて試すときは2秒ほど待つ。
- マップ部屋の扉は、手前の2面のどちらかをクリアしないと開かない。確認で付けた記録を消し忘れると、開いて見える。
- 関所が開く演出を見るには、ワールドの面をちょうど半分より1つ少なくクリアした記録にする。
  `JustClearedStage` に残りの1面の `stageNumber` を入れ、`JustClearedFirstTime = true` にする。その面の記録も付けて部屋へ移る。
  `stageNumber` は全ワールド通しの番号（ワールド2は 11〜32）で、面の番号ではない。演出は約4秒で、スクリーンショット1枚に5秒かかる。
  `Time.timeScale` を 0.08 にし、`RuntimeMapLoader.Instance.LoadStage` で部屋を読み直すと撮れる。場面を読み直すと `timeScale` は1に戻る。
- 再生中にマップを書き換えても、Editor は古いマップのまま動く。再生を止めて `unity-compile` で読み込み直す。
- マップ部屋を初めの場所から確かめるには、先に `StageManager.HubReturnStage = 0` を入れる。その後で `GoToHub` を呼ぶ。
- 自動操作はキー入力を通らない。キーの取り合い（扉とジャンプなど）は、ブラウザで実際のキーを送らないと見つからない。
- スクリーンショットは同じ名前だと上書きされず、`-1` が付いた別名になる。
- タイトルの「マップエディタ」は、ブラウザのエディタ（`tools/web/editor`）を開く。
- 以前のゲーム内のエディタ（`EditorScene`）は残してあるが、タイトルからは入らない。
- 以前のエディタの自動保存は PlayerPrefs にある。テストで上書きしないよう気を付ける。
- 作業用のスクリプトをプロジェクトの `Temp/` に置かない。Editor の終了と起動で消える。
- スクリプトを足すときは、Editor が起動する前にコンパイルが通る状態にしておく。通らないと起動時の確認で止まる。
- 扉をすべて開けて確かめるには、Editor のメニュー「Mouhitotsu/扉をすべて開ける」に印を付ける。ビルドでは効かない。
- 自動操作の跳びは、計算より1コマぶん（約0.17マス）手前に降りる。足場のふちに降りる手順は実機でずれる。
- 実機の当たり判定は `stage.py` より0.02マス広い（Physics2D の contact offset）。トゲやスイッチとの隙間が0.1マスより狭い手順は、実機で結果が変わる。一画面の面も `margin` で確かめる。
- 重力スイッチとボタンは切り替わると0.18秒だけ1.3倍に膨らみ、当たり判定も膨らむ（`Effects.Pop`）。箱は通るたびに切り替えるので、触れさせたくないスイッチから箱を1マス以上離す。
- クリアの記録は PlayerPrefs の `Cleared_<面のID>`。確認で付けた記録は消しておく。面のIDは `w1_1_3` や `w4_4_10` の形。
- ブラウザ版は https://conei7.github.io/mouhitotsu/ にある。
- 家のサーバー（Orange Pi）も同じページを配る。場所は `tools/web/sbc_host.txt`。エディタは `/editor/`。
- 外からは https://mouhitotsu.conei7-finance.workers.dev/ で開く。受けるのは `tools/web/server/worker.mjs`。
- `worker.mjs` を直したら置き直す。置くのは PC の `sbc-ops/scripts` から。
- 置くコマンドは `python mouhitotsu_cloudflare.py deploy-worker`。
- 保存の合言葉を画面やログに出さない。`/api/pair` の返事をそのまま表示しない。
- 家のサーバーの中身は `tools/web/server`。直したら PC の `sbc-ops` で `ops.ps1 deploy mouhitotsu` をする。
- ビルドは `umcp -i mouhitotsu build run -t webgl -o Builds/WebGL`。置くのは `bash tools/publish_web.sh`。
- Project Hub の「遊ぶ」は、PC から Hub へ送った `Builds/WebGL` を出す。送るのは project-hub の待機コマンドで、動いている間だけ5分おきに送る。
- ビルドした後に待機コマンドが動いていなければ、下のコマンドで送る。前に送ってから5分たつまでは送らない（`false` が出る）。
  `node --input-type=module -e "const m = await import('file:///C:/Dev/Services/project-hub/server/agent.js'); console.log(await m.sync())"`
- ビルドのファイルは `.unityweb`。`Build` に残っている `.gz` は前の設定の古いもの。
- プレイ中に F2 を押すと、マップ部屋の扉を全部開けるかどうかが切り替わる。ビルドでも使える。
- WebGL ビルドは `Builds/WebGL` に出す。`.claude/launch.json` の `webgl-build` でアプリ内のブラウザに開ける。
- ブラウザでは実際のキー入力で動かせる。`KeyboardEvent` を canvas と window の両方へ送る。押しっぱなしは keydown と keyup の間を空ける。
- ブラウザでボタンを押すときは、先にマウスを動かしてからクリックする。動かさないと押せない。
- ブラウザで確かめ終えたら、サーバーを止めるだけでなくタブも閉じる。閉じないと BGM が鳴り続ける。
- ブラウザでゲームを開いたら、まず音を止める。`unityInstance` ができたら `SendMessage('GameManager', 'SetMuted', 1)` を送る。
  `SetMuted` は `GameManager` にある。`AudioManager` へ送ると何も起きず、音が鳴る（2026-12-06）。
  アプリ内のブラウザでも音は作者に聞こえる。急に鳴って驚かせた（2026-12-03）。
- ビルド中は Editor が応答しない。`umcp build status` は終わってから読む。
- ゲームのページは `tools/web/index.html`。`publish_web.sh` がこれを置く。ビルドが出す `index.html` は使わない。
- ビルドが終わったかどうかは `Build` の中のファイルの時刻で見る。コードを変えていないと10秒ほどで終わり、`.data` だけが新しくなる。
- ブラウザで面を直接開くには、下の呼び出しをコンソールから使う。`window.unityInstance` はページが用意する。
- キーを読む所は `GameInput` を通す。画面上のボタン（`TouchButton`）も同じ入口に入る。`Input.GetKey` を直接足さない。
- 使える呼び出しは下のとおり。面の番号はカタログの並び順。ワールド1が 1〜10、2が 11〜32、3が 33〜51、4が 52〜73、5が 74〜95。
- ブラウザで付いたクリアの記録は IndexedDB に入る。同じ場所の別のページへ移ってから消す。

```js
unityInstance.SendMessage('GameManager', 'StartStage', 58);  // 4-7 を開く
unityInstance.SendMessage('PauseMenu', 'OnHubClick');        // 面からマップ部屋へ
indexedDB.deleteDatabase('/idbfs');                          // クリアの記録を消す
```
