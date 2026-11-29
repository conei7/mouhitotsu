# ステージの確認用スクリプト

`SurfaceMotor.cs` と同じ手順を Python に写したもの。Unity を開かずに、ステージが想定どおり解けるかを確かめる。

## 使い方

```
python tools/stage_check/world1_1to3.py Assets/Maps/World1
python tools/stage_check/world1_4to6.py Assets/Maps/World1
python tools/stage_check/world1_7.py Assets/Maps/World1
python tools/stage_check/world1_8to9.py Assets/Maps/World1
python tools/stage_check/world1_10.py Assets/Maps/World1
python tools/stage_check/hub_world1.py Assets/Maps/World1
python tools/stage_check/hub_doors.py Assets/Maps/World1/hub.txt
python tools/stage_check/world2.py Assets/Maps/World2
python tools/stage_check/hub_world2.py Assets/Maps/World2
python tools/stage_check/search.py --dead-ends Assets/Maps/World2/2-3.txt
```

- `CLEAR` はゴールに着いたこと、`DEAD` はトゲに当たったことを表す。`TIMEOUT` は時間切れ。
- 名前に `should fail` や `should die` と付いた行は抜け道の確認。ここが `CLEAR` になったら設計を見直す。
- `world1_4to6.py` は 1-4 から 1-6 のマップも書き出す。
- `hub_doors.py` はマップ部屋の扉ごとに、届くかどうかと要るスイッチを調べる。

## 書き方

`stage.solve(名前, マップの文字列, 手順)` を呼ぶ。手順は「条件」と「動作」の組を順に並べる。

- 動作 `('h', 1)` は右を押し続ける。`-1` は左、`0` は離す。
- 動作 `('jump', 0)` はジャンプ。`-1` と `1` は斜めジャンプ。

## 注意

- 箱・ボタン・切り替え壁も再現している。実機と同じ結果になることを、小さなマップで確かめてある。
- 当たり判定の位置が1コマ遅れて更新されるところまで、Unity と同じにしてある。
- `SurfaceMotor.cs` や `GameTuning` の値を変えたら、`stage.py` の先頭の数字も合わせる。

## 解き方を自動で探す

`search.py` は歩く・跳ぶの組み合わせを順に試して、ゴールに届く手順があるかを調べる。

```
python tools/stage_check/search.py Assets/Maps/World1/1-5.txt
python tools/stage_check/search.py --drop-each Assets/Maps/World1/1-5.txt
```

- `SOLVED` は手順が見つかったこと。後ろの文字は手順の要約。`R` は右へ歩く。`JR` は右向きの走りジャンプ。`J` はその場ジャンプ。
- `--drop-each` はスイッチを1個ずつ外して探し直す。外しても解けるなら、そのスイッチ無しの抜け道がある。
- 空中でスイッチに触れるような、手で考えると見落とす経路も見つかる。
- 歩く刻みは約0.33マス。もっと細かい位置合わせが要る手順は見つけられない。
- 圧縮形式（`M2|...`）のマップもそのまま読める。
