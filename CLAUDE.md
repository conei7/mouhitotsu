# G(ravity)++（もうひとつ）で作業するときのメモ

共通の方針は `C:/Dev/Unity/CLAUDE.md` に従う。ここにはこのプロジェクトだけの事実を書く。

## 環境

- Unity 2022.3.62f3、Built-in Render Pipeline。Unity 6 専用の API やパッケージは使わない。
- 入力は旧 `Input` クラスを直接読んでいる。
- MCP for Unity v10.3.0 を入れてある。Editor は `C:/Dev/Unity/tools` の `umcp -i mouhitotsu ...` で操作する。
- プロジェクトは `Active/` にあるので、`unity-open` にはフルパスを渡す。

## どこに何があるか

- 仕様: `SPECIFICATION.md`。決めた理由: `docs/decisions`。
- 移動の計算: `Assets/Scripts/Movement/SurfaceMotor.cs`。テスト: `Assets/Tests/EditMode`。
- 調整値: `Assets/Resources/GameTuning.asset`。配色: `Assets/Resources/VisualTheme.asset`。
- ステージの並び: `Assets/Resources/StageCatalog.asset`。マップ: `Assets/Maps`。
- マップ部屋: `Assets/Maps/World1/hub.txt` と `Assets/Maps/World2/hub.txt`。扉は `Assets/Prefabs/StageDoor.prefab`。
- ワールド2（箱とボタン）のマップ: `Assets/Maps/World2`。作るスクリプトは `tools/stage_check` の3つ。
  `world2.py` が 2-1〜2-6、`world2_7to10.py` が 2-7〜2-10、`hub_world2.py` がマップ部屋。
- 画面の文字のフォント: `Assets/Fonts/NotoSansJP-SemiBold SDF.asset`。入っている字だけを持つ。
- 画面に出す文字を増やしたら `tools/font` の2つを順に実行して、足りない字を足す。足さないと細い別の字で出る。

## 守ること

- 以前のステージ（`Assets/Maps` 直下と `Assets/Data/Maps`）は消さない。
- 空中操作は入れない。無重力でも同じ。
- ステージを足すときは、先に `tools/stage_check` で解けることと抜け道がないことを確かめる。
- マップは `tools/stage_check` のスクリプトが書き出す。マップを直すときはスクリプトのほうを直す。
- `StageCatalog.asset` はワールドごとに面を持つ。面を足すときは Editor のスクリプトで足す（YAML を手で書かない）。
- `SurfaceMotor.cs` を変えたら EditMode テストを通し、`tools/stage_check/stage.py` も合わせる。
- 面とマップ部屋は、幅と高さの合計を36マスまでにする。超えるとカメラがプレイヤーを追い、全体が見えなくなる。
- どの扉の前からでも初めの場所へ戻れるマップ部屋にする。`hub_doors.returns` で確かめる。
- `SETUP_GUIDE.md` と `EDITOR_PLAN.md` は作り直す前の内容。参考にしない。

## 実機で確かめるとき

- TitleScene から再生する。`StageDatabase` と `GameManager` が TitleScene にあるため。
- キーボードなしで操作するには `CharacterBase.SetAutomation(move)` を使う。ジャンプは `AutomationJump(diagonal)`。
- 再生中にマップを書き換えても、Editor は古いマップのまま動く。再生を止めて `unity-compile` で読み込み直す。
- マップ部屋を初めの場所から確かめるには、先に `StageManager.HubReturnStage = 0` を入れる。その後で `GoToHub` を呼ぶ。
- 自動操作はキー入力を通らない。キーの取り合い（扉とジャンプなど）は、ブラウザで実際のキーを送らないと見つからない。
- スクリーンショットは同じ名前だと上書きされず、`-1` が付いた別名になる。
- マップエディタの自動保存は PlayerPrefs にある。テストで上書きしないよう気を付ける。
- 作業用のスクリプトをプロジェクトの `Temp/` に置かない。Editor の終了と起動で消える。
- スクリプトを足すときは、Editor が起動する前にコンパイルが通る状態にしておく。通らないと起動時の確認で止まる。
- クリアの記録は PlayerPrefs の `Cleared_<面のID>`。確認で付けた記録は消しておく。面のIDは `w1_1_3` や `w2_2_10` の形。
- WebGL ビルドは `Builds/WebGL` に出す。`.claude/launch.json` の `webgl-build` でアプリ内のブラウザに開ける。
- ブラウザでは実際のキー入力で動かせる。`KeyboardEvent` を canvas と window の両方へ送る。押しっぱなしは keydown と keyup の間を空ける。
- ブラウザでボタンを押すときは、先にマウスを動かしてからクリックする。動かさないと押せない。
- ブラウザで確かめ終えたら、サーバーを止めるだけでなくタブも閉じる。閉じないと BGM が鳴り続ける。
- ビルド中は Editor が応答しない。`umcp build status` は終わってから読む。
- ビルドしても `index.html` は書き換わらない。終わったかどうかは `Build` の中のファイルの時刻で見る。
- ブラウザで面を直接開くには、`index.html` に1行足す。場所は `createUnityInstance` の `then` の中。確かめ終えたら元に戻す。
- 足す行と、足した後に使える呼び出しは下のとおり。面の番号はワールド1が 1〜10、ワールド2が 11〜20。
- ブラウザで付いたクリアの記録は IndexedDB に入る。同じ場所の別のページへ移ってから消す。

```js
window.unityInstance = unityInstance;                        // index.html に足す行
unityInstance.SendMessage('GameManager', 'StartStage', 17);  // 2-7 を開く
unityInstance.SendMessage('PauseMenu', 'OnHubClick');        // 面からマップ部屋へ
indexedDB.deleteDatabase('/idbfs');                          // クリアの記録を消す
```
