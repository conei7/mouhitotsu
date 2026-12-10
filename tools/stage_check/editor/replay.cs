// 自動探索の手順（tools/stage_check/replay.py が書き出したもの）を、いまの面でそのまま再生する。
// 手順は Library/stage_check/replay.txt から読む。結果は SessionState "mhauto" に書く。読むのは read_log.cs
// 再生中の面で実行する: umcp -i mouhitotsu code execute -f tools/stage_check/editor/replay.cs
// マップ部屋では手順を終えたら止まる。通った扉と最後に立っている扉を書く。hub_replay.sh から使う
// 手に8つめの値（計算でその手を始めた秒）があれば、計算より先に進まない。1手の長さも計算より短くしない。
// 実機が速すぎると、重力スイッチを1秒の待ちの内に踏み直して切り替わらない（2026-12-10、4-6 など）
var c = UnityEngine.Object.FindObjectOfType<CharacterBase>();
if (c == null) return "no player";
string stage = StageManager.CurrentStageData != null ? StageManager.CurrentStageData.name : "";
string[] lines = System.IO.File.ReadAllLines(System.IO.Path.Combine(UnityEngine.Application.dataPath, "../Library/stage_check/replay.txt"));
string[] parts = null;
foreach (string line in lines) { string[] f = line.Split(new char[] { (char)59 }, System.StringSplitOptions.RemoveEmptyEntries); if (f[0] == stage) parts = f; }
if (parts == null) return "no replay for " + stage;
System.Globalization.CultureInfo inv = System.Globalization.CultureInfo.InvariantCulture;
int count = parts.Length - 1;
string[] kind = new string[count]; float[] v = new float[count]; Vector2[] from = new Vector2[count]; Vector2[] to = new Vector2[count]; float[] wait = new float[count]; float[] simT = new float[count];
for (int k = 0; k < count; k++)
{
    string[] f = parts[k + 1].Split(',');
    kind[k] = f[0];
    v[k] = float.Parse(f[1], inv);
    from[k] = new Vector2(float.Parse(f[2], inv), float.Parse(f[3], inv));
    to[k] = new Vector2(float.Parse(f[4], inv), float.Parse(f[5], inv));
    wait[k] = float.Parse(f[6], inv);
    simT[k] = f.Length > 7 ? float.Parse(f[7], inv) : -1f;   // 前の形の手順には無い
}
int i = 0;
int phase = 0;              // 0: 始める前  1: 歩いている  2: 跳んで離れるのを待つ  3: 着地を待つ  4: 待つ
float mark = 0f;
float holdUntil = 0f;
float worst = 0f;
int retries = 0;
bool corrected = false;
bool flipped = false;
float corrDir = 1f;
float bestDist = 0f;
bool verbose = System.IO.File.Exists(System.IO.Path.Combine(UnityEngine.Application.dataPath, "../Library/stage_check/verbose.txt"));
float t0 = UnityEngine.Time.time;
bool done = false;
float stepStart = -1f;
float endUntil = -1f;
bool hub = UnityEngine.Object.FindObjectOfType<StageDoor>() != null;
System.Collections.Generic.HashSet<int> seen = new System.Collections.Generic.HashSet<int>();
UnityEditor.SessionState.SetString("mhauto", stage + " replay " + count + " steps\n");
System.Action<string> log = delegate (string text)
{
    string line = (UnityEngine.Time.time - t0).ToString("F2") + " " + text + " p=(" + c.transform.position.x.ToString("F2") + "," + c.transform.position.y.ToString("F2") + ")";
    UnityEditor.SessionState.SetString("mhauto", UnityEditor.SessionState.GetString("mhauto", "") + line + "\n");
};
UnityEditor.EditorApplication.CallbackFunction cb = null;
cb = delegate
{
    if (!UnityEditor.EditorApplication.isPlaying || c == null) { UnityEditor.EditorApplication.update -= cb; return; }
    if (done) return;
    Vector2 p = c.transform.position;
    float now = UnityEngine.Time.time;
    if (c.IsInGoal) { done = true; c.SetAutomation(0f); log("GOAL step " + i + "/" + count + " worst drift " + worst.ToString("F2")); return; }
    if (!c.IsAlive) { done = true; log("DEAD at step " + i + " " + (i < count ? kind[i] : "")); return; }
    if (now - t0 > 90f) { done = true; c.SetAutomation(0f); log("TIMEOUT at step " + i); return; }
    bool grounded = c.IsGrounded;
    if (hub && StageDoor.Active != null) seen.Add(StageDoor.Active.StageNumber);
    if (phase == 4)
    {
        if (now < holdUntil || !grounded) return;
        float drift = Vector2.Distance(p, to[i]);
        if (drift > worst) worst = drift;
        if (verbose) log("step " + i + " " + kind[i] + " " + v[i] + " done, drift " + drift.ToString("F2") + " n=" + c.SurfaceNormal.ToString("F1"));
        if (drift > 0.5f) log("drift " + drift.ToString("F2") + " after step " + i + " " + kind[i] + " expected (" + to[i].x.ToString("F2") + "," + to[i].y.ToString("F2") + ")");
        i++; phase = 0; retries = 0; corrected = false;
    }
    if (i >= count && hub)
    {
        done = true; c.SetAutomation(0f);
        log("ROUTE END doors=" + string.Join(",", System.Linq.Enumerable.Select(seen, n => n.ToString())) + " active=" + (StageDoor.Active != null ? StageDoor.Active.StageNumber.ToString() : "none") + " worst drift " + worst.ToString("F2"));
        return;
    }
    if (i >= count)
    {
        // 計算では跳んでいる途中でゴールに触れていても、実機では少し手前に降りることがある。最後の向きへ少し歩く
        if (endUntil < 0f) { endUntil = now + 1.5f; c.SetAutomation(v[count - 1] >= 0 ? 1f : -1f); }
        if (now > endUntil) { done = true; c.SetAutomation(0f); log("END without goal, worst drift " + worst.ToString("F2")); }
        return;
    }
    if (phase == 5)
    {
        // 前の手の着地が計算と少しずれた。ゆっくり歩いて、計算上の場所へ寄せてから次の手に移る
        if (!grounded) { phase = 0; return; }
        float dist = Vector2.Distance(p, from[i]);
        if (dist < 0.03f || now - mark > 2f) { c.SetAutomation(0f); corrected = true; phase = 0; return; }
        if (dist > bestDist + 0.01f)
        {
            if (!flipped) { flipped = true; corrDir = -corrDir; bestDist = dist; }
            else { c.SetAutomation(0f); corrected = true; phase = 0; return; }
        }
        if (dist < bestDist) bestDist = dist;
        c.SetAutomation(corrDir * 0.3f);
        return;
    }
    if (phase == 0)
    {
        if (!grounded) return;
        // 計算の時間より先に進まない。1手の長さも計算より短くしない（スイッチの待ち時間を計算と合わせる）
        if (simT[i] > 0f && now - t0 < simT[i]) return;
        if (i > 0 && simT[i] > 0f && simT[i - 1] >= 0f && stepStart > 0f && now - stepStart < simT[i] - simT[i - 1]) return;
        float off = Vector2.Distance(p, from[i]);
        if (!corrected && off > 0.04f && off < 1.2f)
        {
            phase = 5; mark = now; corrDir = 1f; flipped = false; bestDist = off;
            c.SetAutomation(corrDir * 0.3f);
            return;
        }
        if (kind[i] == "w" || kind[i] == "sw")
        {
            if (Vector2.Distance(from[i], to[i]) < 0.02f) { phase = 4; holdUntil = now + wait[i]; stepStart = now; return; }
            c.SetAutomation(v[i], kind[i] == "sw"); phase = 1; mark = now; stepStart = now;
        }
        else
        {
            if (kind[i] == "sjw") c.SetAutomation(v[i], true);
            else c.SetAutomation(kind[i] == "jw" ? v[i] : 0f);
            c.AutomationJump(kind[i] == "d" ? v[i] : 0f);
            phase = 2; mark = now; if (retries == 0) stepStart = now;
        }
        return;
    }
    if (phase == 1)
    {
        Vector2 d = (to[i] - from[i]).normalized;
        if (!grounded) { phase = 3; return; }
        // 短い歩き（足場の上で止まる手）は、止まる所の手前0.3マスをゆっくり歩く。1コマで0.17マス進むので、足場の端で行き過ぎて落ちる
        if (kind[i] == "w" && Vector2.Distance(from[i], to[i]) < 0.8f && -Vector2.Dot(p - to[i], d) < 0.3f) c.SetAutomation(v[i], true);
        if (Vector2.Dot(p - to[i], d) >= -0.02f || now - mark > (kind[i] == "sw" ? 4f : 1.5f)) { c.SetAutomation(0f); phase = 4; holdUntil = now + wait[i] + 0.05f; }
        return;
    }
    if (phase == 2)
    {
        if (!grounded) { c.SetAutomation(0f); phase = 3; }
        else if (now - mark > 0.06f && now - mark <= 0.3f) c.SetAutomation(0f);  // 跳べていないまま歩き続けると、トゲの手前で跳ぶ手はトゲに入る
        else if (now - mark > 0.3f)
        {
            // 跳べなかった。面に入った直後などは入力が通らないことがあるので、やり直す
            retries++;
            if (retries <= 5) { log("retry jump at step " + i); phase = 0; }
            else { c.SetAutomation(0f); phase = 4; holdUntil = now + wait[i] + 0.05f; }
        }
        return;
    }
    if (phase == 3)
    {
        if (grounded) { c.SetAutomation(0f); phase = 4; holdUntil = now + wait[i] + 0.1f; }
        return;
    }
};
UnityEditor.EditorApplication.update += cb;
return "replaying " + stage + " (" + count + " steps)";
