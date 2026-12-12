# 面を順に開き、replay.cs で手順を再生して、ゴールしたかを1行ずつ出す。
# 使い方（プロジェクトのフォルダで）: bash tools/stage_check/stage_replay.sh <手順のファイル> <面のID>...
#   例: python tools/stage_check/sure_replay.py Library/stage_check/sure.txt Assets/Maps/World4/4-27.txt
#       bash tools/stage_check/stage_replay.sh Library/stage_check/sure.txt w4_4_27
# 手順の面の名前は遊ぶ順の名前（4-27 なら 4-5）。Editor が開いていて再生していないこと。終わると再生を止める。
set -u
cd "$(dirname "$0")/../.."
export PYTHONIOENCODING=utf-8
PY=$(cat C:/Dev/Unity/tools/.umcp_python)
u() { "$PY" C:/Dev/Unity/tools/umcp.py -i mouhitotsu "$@" 2>&1; }
cp "$1" Library/stage_check/replay.txt; shift
u editor play >/dev/null; sleep 10
for id in "$@"; do
  echo "$id" > Library/stage_check/stage_id.txt
  u code execute -f tools/stage_check/editor/go_stage.cs >/dev/null; sleep 5
  s=$(u code execute -f tools/stage_check/editor/read_log.cs | grep -o "stage=[^ \"]*" | head -1)
  u code execute -f tools/stage_check/editor/replay.cs > /tmp/rp_start.txt
  if grep -q "no replay\|no player" /tmp/rp_start.txt; then echo "$id $s: $(grep -o "no replay[^\"]*\|no player" /tmp/rp_start.txt | head -1)"; continue; fi
  r=""
  for i in $(seq 1 ${LOOPS:-30}); do
    sleep 4; r=$(u code execute -f tools/stage_check/editor/read_log.cs)
    case "$r" in *GOAL*|*DEAD*|*TIMEOUT*|*"no replay"*) break;; esac
  done
  echo "$id $s: $(echo "$r" | grep -o "GOAL.*\|DEAD.*\|TIMEOUT.*" | head -1 | cut -c1-100) $(grep -o 'no replay[^"]*\|no player' /tmp/rp_start.txt)"
  echo "$r" | grep -o "drift [0-9.]* after[^|]*" | head -n 3 | sed "s/^/    /"
  sleep 3
done
u editor stop | tail -1
