# G(ravity)++（もうひとつ）

重力をもう1本足して進む2Dアクションパズル。

ブラウザで遊べる: https://conei7.github.io/mouhitotsu/

![G(ravity)++](tools/web/img/card.jpg)

## どんなゲームか

- 下向きの重力は消せない。スイッチを踏むと、そこへ重力がもう1本足される。
- 右を足すと世界が45°傾き、床と右の壁が坂になる。
- 上を足すと下と打ち消し合って浮く。壁を蹴ると次の面までまっすぐ飛ぶ。
- 跳んだら着地まで操作できない。跳ぶ前に軌道の点線が出るので、着地点を読んでから跳ぶ。
- 面を選ぶ場所も歩いて回れる部屋になっている。面をクリアすると部屋へ戻り、次の扉が開く。
- 星は取らなくても先へ進める。集めると見た目を変えられる。

使うものはワールドごとに増える。

| ワールド | 使うもの |
|---|---|
| 1 | 歩くと跳ぶだけ |
| 2 | 重力スイッチ |
| 3 | 重力スイッチとボタン |
| 4 | 重力スイッチとボタンと箱 |
| 5 | 無重力と、ここまでの全部 |

## 操作

| キー | 動き |
|------|------|
| A / D（← / →） | 歩く |
| Space（W / ↑） | ジャンプ |
| S（↓） | 扉に入る（マップ部屋） |
| Q / E | 左右へ跳ぶ |
| Shift | ゆっくり歩く |
| Tab（M） | 全体を見る |
| R | やり直し |
| Esc | ポーズ |

スマホやタブレットでは、画面にボタンが出る。

## 開発環境

- Unity 2022.3.62f3（Built-in Render Pipeline）
- TextMeshPro、DOTween
- MCP for Unity v10.3.0（Editor を外から操作するためのパッケージ）

## フォルダ

| 場所 | 中身 |
|------|------|
| `Assets/Scripts/Movement` | 移動の計算 |
| `Assets/Scripts/Player` | プレイヤーの入力と表示 |
| `Assets/Scripts/Core` | 重力、ステージの読み込み、進行 |
| `Assets/Scripts/Obstacles` | スイッチ、トゲ、箱、ボタン、切り替え壁 |
| `Assets/Resources` | 調整値、配色、ステージの並び |
| `Assets/Maps` | ステージのテキスト |
| `Assets/Tests/EditMode` | 移動のテスト |
| `tools/stage_check` | ステージが解けるかを確かめる Python スクリプト |
| `tools/web` | ゲームのページ、マップのエディタ、面に点を付けるページ |
| `docs/decisions` | 決めたことの記録 |

仕様は [SPECIFICATION.md](SPECIFICATION.md) に、使った素材は [CREDITS.md](CREDITS.md) にまとめている。
