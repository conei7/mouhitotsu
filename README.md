# G(ravity)++（もうひとつ）

重力をもうひとつ足して進む2Dアクションパズル。

## どんなゲームか

- 下向きの重力は消せない。スイッチを踏むと、そこへ重力がもう1本足される。
- 右を足すと世界が45°傾き、床と右の壁が坂になる。
- 上を足すと下と打ち消し合って浮く。壁を蹴ると次の面までまっすぐ飛ぶ。
- 跳んだら着地まで操作できない。跳ぶ前に軌道の点線が出るので、着地点を読んでから跳ぶ。
- 面を選ぶ場所も歩いて回れる部屋になっていて、扉から各面に入る。
- ワールドごとに使うものが1つずつ増える。ワールド1は歩くと跳ぶだけ、ワールド2で重力が出てくる。
- ワールド7では箱とボタンも使う。箱は押せず、重力を変えて滑らせる。ワールド3〜6はこれから作る。

## 操作

| キー | 動き |
|------|------|
| A / D（← / →） | 歩く |
| Space（W / ↑） | ジャンプ |
| S（↓） | 扉に入る（マップ部屋） |
| Q / E | 斜めジャンプ（無重力のとき） |
| Shift | ゆっくり歩く |
| R | やり直し |
| Esc | ポーズ（タイトルでは終了） |

## 開発環境

- Unity 2022.3.62f3（Built-in Render Pipeline）
- TextMeshPro、DOTween
- MCP for Unity v10.3.0（Editor を外から操作するためのパッケージ）

## フォルダ

| 場所 | 中身 |
|------|------|
| `Assets/Scripts/Movement` | 移動の計算（Unity のコンポーネントに頼らない） |
| `Assets/Scripts/Player` | プレイヤーの入力と表示 |
| `Assets/Scripts/Core` | 重力、ステージの読み込み、進行 |
| `Assets/Scripts/Obstacles` | スイッチ、トゲ、箱、ボタン、切り替え壁 |
| `Assets/Scripts/MapEditor` | ゲーム内のマップエディタ |
| `Assets/Resources` | 調整値、配色、ステージの並び |
| `Assets/Maps` | ステージのテキスト |
| `Assets/Tests/EditMode` | 移動のテスト |
| `tools/stage_check` | ステージが解けるかを確かめる Python スクリプト |
| `tools/sfx` | 効果音を作る Python スクリプト |
| `tools/webgl_serve` | WebGL ビルドを手元のブラウザで開くサーバー |
| `docs/decisions` | 決めたことの記録 |

仕様は [SPECIFICATION.md](SPECIFICATION.md) にまとめている。
