# マップ部屋の扉ごとに、初めの場所から扉の前まで Editor で自動操作を動かす。扉に入れるかを見る。
# 使い方（プロジェクトのフォルダで）: bash tools/stage_check/hub_replay.sh <ワールドの番号> <扉の番号...>
#   例: bash tools/stage_check/hub_replay.sh 4 $(seq 1 20)
# 手順は hub_route.py が Library/stage_check/hub_routes/w<番号> に書く。書き直さずに再生だけするときは NOGEN=1 を付ける。
# 「no route」の扉は、WIDE=1 を付けた hub_route.py で書いてから NOGEN=1 で再生する。
# 1行に1扉ずつ「ROUTE END doors=通った扉 active=いま入れる扉」と出る。active が扉の stageNumber なら入れる。
# Editor が開いていて再生していないこと。終わると再生を止める。
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
export PATH="/c/Dev/Unity/tools:$PATH"
PY=$(cat C:/Dev/Unity/tools/.umcp_python)
u() { "$PY" C:/Dev/Unity/tools/umcp.py -i mouhitotsu "$@" 2>&1; }
w=$1; shift
d=Library/stage_check/hub_routes/w$w
mkdir -p "$d"
[ -n "${NOGEN:-}" ] || python tools/stage_check/hub_route.py "Assets/Maps/World$w/hub.txt" "$w" "$d" "$@" 2>&1 | grep -v "^door .* at"
timeout 300 unity-compile mouhitotsu >/dev/null 2>&1
u editor play >/dev/null; sleep 10
for n in "$@"; do
  [ -f "$d/hub_$n.txt" ] || { echo "door $n: no route"; continue; }
  u code execute "StageManager.HubReturnStage = 0; StageManager.GoToHub($w); return \"hub\";" >/dev/null; sleep 6
  cp "$d/hub_$n.txt" Library/stage_check/replay.txt
  u code execute -f tools/stage_check/editor/replay.cs >/dev/null
  r=""
  for i in $(seq 1 45); do
    sleep 4; r=$(u code execute -f tools/stage_check/editor/read_log.cs)
    case "$r" in *"ROUTE END"*|*DEAD*|*TIMEOUT*) break;; esac
  done
  echo "door $n: $(echo "$r" | grep -o "ROUTE END.*\|DEAD.*\|TIMEOUT.*" | head -1 | cut -c1-110)"
done
u editor stop | tail -1
