# ステージの確認用スクリプト

`SurfaceMotor.cs` と同じ手順を Python に写したもの。Unity を開かずに、ステージが想定どおり解けるかを確かめる。

## 使い方

```
python tools/stage_check/world1.py Assets/Maps/World1
python tools/stage_check/hub_world1.py Assets/Maps/World1
python tools/stage_check/world2.py Assets/Maps/World2
python tools/stage_check/hub_world2.py Assets/Maps/World2
python tools/stage_check/hub_doors.py Assets/Maps/World2/hub.txt
python tools/stage_check/unused_world4.py Assets/Maps/Unused/World4
python tools/stage_check/unused_hub_world4.py Assets/Maps/Unused/World4
python tools/stage_check/world3.py Assets/Maps/World3
python tools/stage_check/hub_world3.py Assets/Maps/World3
python tools/stage_check/world4.py Assets/Maps/World4
python tools/stage_check/world4_7to10.py Assets/Maps/World4
python tools/stage_check/hub_world4.py Assets/Maps/World4
python tools/stage_check/world5.py Assets/Maps/World5
python tools/stage_check/hub_world5.py Assets/Maps/World5
python tools/stage_check/search.py --dead-ends Assets/Maps/World4/4-3.txt
```

- `CLEAR` はゴールに着いたこと、`DEAD` はトゲに当たったことを表す。`TIMEOUT` は時間切れ。
- 名前に `should fail` や `should die` と付いた行は抜け道の確認。ここが `CLEAR` になったら設計を見直す。
- スクリプトの名前はワールドの番号で始まる。どれもマップを書き出してから確かめる。
- `world1.py` と `unused_world4.py` は面ごとに3つを見る。解けること・詰む状態の無いこと・大きさが決まりどおりであること。
- 大きさの決まりは2つ。一画面の面は幅と高さの合計が36マスまで。広い面（`wide=True`）は36マスを超えること。
- `search.SLOW_MOVES` を True にすると、ゆっくり歩く手（Shift）も試す。`world1.py` は 1-4 から後ろで使う。
- ゆっくり歩く手は `replay.cs` でも再生できる（`sw` と `sjw`）。`editor/slow_drop.cs` は 1-4 だけを試す古い手順。
- `stagekit.each_needed` は足場を1つずつ外す。外しても解ける足場があれば NG。
- `stagekit.ways_needed` は手を1種類ずつ禁じる。ゆっくり・ふつうの跳び・歩いて落ちるのうち、要ると決めた種類を見る。
- 広い面は `stagekit.Canvas` で組む。行と列の番号で壁やトゲを置くと、外枠の付いたマップになる。
- 広い面はトゲを0.15マス大きくしても解けることも見る（`margin`）。踏み切りに余裕が無い面を見つける。
- 面ごとに `jumps` と秒数が出る。歩けば済む所は歩く手順（`search.plain`）で数えた、跳ぶ回数と通す時間。
- 後ろの面が決めた秒数より長いことは `stagekit.rising` が見る。
- `unused_world4.py` はボタンを1個ずつ外す。要るボタンは外すと解けず、おとりは外しても解けることを見る。
- `unused_world4.py` は引数の2つめにファイル名を渡すと、10面ぶんの手順を書き出す。`replay.cs` で再生する。
- `hub_doors.py` はマップ部屋の扉ごとに、届くかどうかと要るスイッチを調べる。
- どの扉の前からでも初めの場所へ戻れるかは `hub_doors.returns` が調べる。`hub_world1.py` と `hub_world4.py` が呼ぶ。
- 共通の部品は `stagekit.py` にある。マップの書き出し、解けるかの確認、道すじの再生。
- `unused_world4.py` は自動探索の手順でボタンを踏んだ順も出す。外したワールド4の 4-3 は 0 1 2、4-8 は 0 1 になる。
- `world2.py`・`world3.py`・`world5.py` は置いたものを1個ずつ外す。全部が要ることを見る。
- この3つは自動探索の手順で触れた順も出す。決めた順と違えば NG になる。
- `world5.py`・`hub_world4.py`・`hub_world5.py` は終わるまで1〜3分かかる。調べる状態が多い。
- 扉の名前が重ならない間隔かは `hub_doors.spacing` が見る。扉ごとに要るスイッチの種類は `hub_doors.expect_needs` が見る。
- 星がゴールより難しいかは2つの道具で見る。どちらも目安で、作者の点とはあまり合わなかった（2026-12-11）。
  - `star_cost.py` は星に触れてゴールするとスイッチを何回多く切り替えるかをマスごとに出す。
  - `star_risk.py` は星の道でトゲに当たりうる所がゴールの道より何個多いかを数える。
- ワールド2の面の下書きは `drafts` に置く。`from w2kit import *` で world2.py の確かめる関数が使える。マップは `Library/stage_check/drafts` に出る。
- ワールド3〜5の下書きは `w3kit`・`w4kit`・`w5kit` を読み込む。使えるのはワールドのスクリプトの先頭だけ。
- 星を取るとゴールより何回多く切り替えるかは `star_check.star_extra` で確かめる。ワールド3の星で使う。
- 最後に結果を1行で出すのは、ワールド1・2・3・5の8個と、外したワールド4の2個。`world4_7to10.py` と `hub_world4.py` も出す。
  出るのは `ALL OK` か `SOMETHING FAILED`。

## Editor で通しで確かめる

計算で解けた面を、実機でも同じ手順で動かす。`tools/stage_check/editor` の C# を `umcp code execute -f` で実行する。

```
python tools/stage_check/unused_world4.py Assets/Maps/Unused/World4 Library/stage_check/replay.txt
python tools/stage_check/world3.py Assets/Maps/World3 Library/stage_check/replay.txt
echo w3_3_3 > Library/stage_check/stage_id.txt
```

- TitleScene から再生し、`go_stage.cs` で面へ移る。行き先は `stage_id.txt` に書いた面のID。
- `follow.cs` は `routes.txt` の道すじを再生する。書き出していたのは作り直す前の `unused_world4.py` で、いまは書き出すスクリプトが無い。
- `world1.py` と `unused_world4.py` は引数の2つめに、10面ぶんの手順を書き出す。`replay.cs` で再生する。
- `replay.cs` は自動探索の手順をそのまま再生する。壁や天井を歩く面に使う。手順は `world2.py`・`world3.py`・`world5.py` か `replay.py` が書き出す。
- どちらも結果を `read_log.cs` で読む。`GOAL` が出れば通っている。
- 書き出す手順は `search.plain` のもの。歩けば済む所は歩き、トゲを太らせても通る道を選ぶ。
- 最後の手を終えてもゴールしていなければ、同じ向きへ1.5秒歩く。計算では跳んでいる途中でゴールに触れる面があるため。
- `replay.cs` は1手ごとに、計算上の場所とのずれを見る。ずれていたら、ゆっくり歩いて寄せてから次の手に移る。
- 跳ぶ手で跳べなかったときは、0.06秒で歩くのを止めてからやり直す。止めないと、トゲの手前で跳ぶ手はトゲに入る。
- 星を取る手順は `star_replay.py` が書き出す。トゲを太らせても取れるかも、ここで分かる。
- 避けて跳ぶボタンのある面は、`BTNH=0.5` を付けて `star_replay.py` で書き出す。ボタンを大きくして探すので、かすらない道になる。
- 実機のスイッチは計算より0.02広い。乗った重力スイッチから0.02だけ離れて踏み直す手順は、実機では踏み直しにならない。
- 跳びながら重力スイッチに触れると、着地が計算と0.2マスほどずれる。重力の変わるコマが1〜2コマ違うため。
- 手順の「待つ秒数」には、箱が落ちきるまでの待ちが入らない。同じスイッチを続けて踏む面（4-3）は、実機で1秒の待ちに当たって切り替わらないことがある。
- 再生中にマップを書き換えたら、再生を止めて読み込み直す。
- 手順の8つめの値は、計算でその手を始めた秒。`replay.cs` はこの秒より先に進まず、1手の長さも計算より短くしない。
- 実機が計算より速く進むと、重力スイッチを1秒の待ちの内に踏み直して切り替わらない。8つめの値が無い前の手順もそのまま再生できる。
- 足場の上で止まる短い歩きは、止まる所の手前0.3マスをゆっくり歩く。実機は1コマで約0.17マス進み、足場の端で行き過ぎて落ちる。
- `star_replay.py` はゴールに0.1マス深く重なったときに着いたと見る。深さは `GOALD` で変える（ふだんは0.8）。ゴールのふちをかすめる手は実機で届かない。
- 無重力で壁と床の隅から跳ぶと、実機は壁から跳ぶ。計算は床から跳ぶ。`CORNERDEAD=1` を付けると隅に立つ手を使わない手順を探す。
- スイッチやボタンのそばを通る面は、`SWH` を大きくして `BTNH` を小さくして探すと実機で通りやすい。避けるスイッチから離れ、踏むボタンは深く踏む手順になる。
- 面をまとめて通すときは `sure_replay.py` で手順を書き、`stage_replay.sh` で再生する。1面ずつ `GOAL` か `DEAD` が出る。
  - `sure_replay.py` はスイッチとボタンの当たりを ±0.1 変えても同じになる手順を探す。手順の面の名前は遊ぶ順の名前になる。
  - 手順が見つからない面は、跳びながら宙のスイッチに触れないと解けない形の疑いがある。実機では通らないことが多い（2026-12-12 の 4-5・4-10）。
  - 星を取ってからゴールする手順は `star_sure.py` で探す。`star_replay.py` の手順より実機でずれにくい。
  - ワールドのスクリプトでは `star_route.py` の `star_sure` を呼ぶ。この手順が無い星を NG にする。
- 同じ面の作り直しをいくつかの AI に頼んで比べるときは `contest.py` を使う。流れと依頼文は `docs/design/作り直しを比べる.md`。
  - 長い面は `LOOPS=45` を付けて `stage_replay.sh` を動かす。結果を待つ回数が増える（1回4秒）。

### 小さい仕掛け（ワールド7）を確かめる

```
python tools/stage_check/world7.py
node tools/stage_check/quick.mjs --graph Assets/Maps/World7/1.txt
node tools/stage_check/quick.mjs --sure Library/stage_check/replay.txt Assets/Maps/World7/1.txt
```

- `world7.py` は仕掛けの置き場のマップの表。`--write` を付けると書き出して面の一覧に足す。考え方は `docs/design/仕掛けの置き場.md`。
- `quick.mjs` は `stage.py` と `search.py` を写して速くした物。小さい部屋なら1秒ほどで終わる。使い方は先頭に書いてある。
- `quick_same.py` は、`quick.mjs` の答えが元の Python と同じかを見る。`SurfaceMotor.cs` や `stage.py` を直したら動かす。
- `--graph` は遊ぶ人から見た場面のつながりを全部出す。詰む場面と、行き方が何通りあるかが分かる。
- `--drop` は物を1つずつ外す。`--live` は箱が動いている間に急ぐ手も試す。`--check` はこの2つをまとめて見る。
- `--sure` は当たりが少しずれても通る手順を書く。

窓を出さずに、本物のゲームで手順を通す。

```
Unity.exe -batchmode -projectPath . -executeMethod StageReplay.RunBatch -logFile replay_unity.log
```

- 手順は `Library/stage_check/replay.txt`。結果は `Library/stage_check/replay.log` で、全部通ると最後の行が `ALL OK` になる。
- 面の名前は面の一覧に入っている物だけ開ける。足した面は先に `-executeMethod CatalogSync.Import` で取り込む。
- `-quit` は付けない。付けると遊ぶ前に終わる。

### マップ部屋の扉を確かめる

```
bash tools/stage_check/hub_replay.sh 4 $(seq 1 20)
```

- `hub_replay.sh` は扉ごとに、部屋の初めの場所から扉の前まで自動操作を動かす。
- 手順は `hub_route.py` が `Library/stage_check/hub_routes` に書く。扉の当たりの中に立った所で着いたと見る。空中でかすめただけでは扉に入れない。
- `replay.cs` はマップ部屋では最後の手で止まり、`ROUTE END` の行に入れる扉を `active=` で出す。扉の `stageNumber` が出れば入れる。
- `no route` の扉は `WIDE=1` を付けて `hub_route.py` で書く。その後 `NOGEN=1` を付けて再生だけする。広く探すので時間がかかる。

### 始まりから終わりまでのつながりを確かめる

TitleScene を開いて、メニュー「Mouhitotsu/つながりを確かめる」を実行する。約4分かかる。

- 記録の無い状態で ▶ を押し、面・マップ部屋・次のワールドの扉をたどって終わりの場面まで行く。
- 扉が開くか・関所が開くか・行き先が合っているかは、ゲームと同じ処理で見る。
- 面のクリアは命令で済ませる。扉の前へもプレイヤーを直に置く。面が解けるかは上のスクリプトで見る。
- 結果は `Library/stage_check/chain.log` に出る。最後の行が `ALL OK` なら通っている。
- 今ある記録は初めに退避して、終わったら元に戻す。

## 書き方

`stage.solve(名前, マップの文字列, 手順)` を呼ぶ。手順は「条件」と「動作」の組を順に並べる。

- 動作 `('h', 1)` は右を押し続ける。`-1` は左、`0` は離す。
- 動作 `('jump', 0)` はジャンプ。`-1` と `1` は斜めジャンプ。

## 注意

- 箱・ボタン・切り替え壁も再現している。実機と同じ結果になることを、小さなマップで確かめてある。
- 当たり判定の位置が1コマ遅れて更新されるところまで、Unity と同じにしてある。
- 1コマ遅れのせいで、箱とプレイヤーは少し重なることがある。重なったときの止まり方も Unity に合わせた。いちばん浅く重なっている向きへ押し込む動きだけが止まる。
- 重力スイッチに触れる範囲は、プレハブと同じ0.9マス四方にしてある。
- `SurfaceMotor.cs` や `GameTuning` の値を変えたら、`stage.py` の先頭の数字も合わせる。

## 解き方を自動で探す

`search.py` は歩く・跳ぶの組み合わせを順に試して、ゴールに届く手順があるかを調べる。

```
python tools/stage_check/search.py Assets/Maps/World2/2-5.txt
python tools/stage_check/search.py --drop-each Assets/Maps/World2/2-5.txt
```

- `SOLVED` は手順が見つかったこと。後ろの文字は手順の要約。`R` は右へ歩く。`JR` は右向きの走りジャンプ。`J` はその場ジャンプ。
- `--drop-each` はスイッチを1個ずつ外して探し直す。外しても解けるなら、そのスイッチ無しの抜け道がある。
- 空中でスイッチに触れるような、手で考えると見落とす経路も見つかる。
- 歩く刻みは約0.33マス。もっと細かい位置合わせが要る手順は見つけられない。
- 圧縮形式（`M2|...`）のマップもそのまま読める。
- スイッチやボタンを踏んだ後は、続けて踏めない時間が過ぎるまでその場で待つ。待たないと「もう一度踏む」手を見落とす。

## 全部の手順について決まりを確かめる

届く状態と手を全部並べて返すのが `search.explore(マップ)`。
「ボタンを押すとき、箱は必ず通路の外にある」のような決まりを、破っている手が1つも無いことで確かめられる。
使い方は `world4_7to10.py` の `check_all` を見る。

箱のある面では `--drop-each`（箱を外して探し直す方法）が当てにならない。
箱が無いと重力を戻す人がいなくなり、壁を歩いて上がれてしまう。
- `route.py` は作者の想定解（`routes/` の下の印を書いた絵）どおりに、区間ごとに通れるかを見る。一番短い解き方が印を通らなければ、近道の疑いとして出す。
