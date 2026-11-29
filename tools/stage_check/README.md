# ステージの確認用スクリプト

`SurfaceMotor.cs` と同じ手順を Python に写したもの。Unity を開かずに、ステージが想定どおり解けるかを確かめる。

## 使い方

```
python tools/stage_check/world1_1to3.py Assets/Maps/World1
python tools/stage_check/world1_4to6.py tools/stage_check Assets/Maps/World1
python tools/stage_check/world1_7.py Assets/Maps/World1
python tools/stage_check/world1_8to9.py Assets/Maps/World1
python tools/stage_check/world1_10.py Assets/Maps/World1
python tools/stage_check/hub_world1.py Assets/Maps/World1
```

- `CLEAR` はゴールに着いたこと、`DEAD` はトゲに当たったことを表す。`TIMEOUT` は時間切れ。
- 名前に `should fail` や `should die` と付いた行は抜け道の確認。ここが `CLEAR` になったら設計を見直す。
- `world1_4to6.py` は 1-4 から 1-6 のマップも書き出す。

## 書き方

`stage.solve(名前, マップの文字列, 手順)` を呼ぶ。手順は「条件」と「動作」の組を順に並べる。

- 動作 `('h', 1)` は右を押し続ける。`-1` は左、`0` は離す。
- 動作 `('jump', 0)` はジャンプ。`-1` と `1` は斜めジャンプ。

## 注意

- 箱、ボタン、切り替え壁はまだ再現していない。重力スイッチとトゲだけを扱う。
- `SurfaceMotor.cs` や `GameTuning` の値を変えたら、`stage.py` の先頭の数字も合わせる。
