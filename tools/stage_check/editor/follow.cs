// いまの面を、world1.py や unused_world4.py が書き出した道すじどおりに自動操作する。
// 道すじは Library/stage_check/routes.txt から読む。結果は SessionState "mhauto" に書く。読むのは read_log.cs
// 再生中の面で実行する: umcp -i mouhitotsu code execute -f tools/stage_check/editor/follow.cs
var c = UnityEngine.Object.FindObjectOfType<CharacterBase>();
if (c == null) return "no player";
string stage = StageManager.CurrentStageData != null ? StageManager.CurrentStageData.name : "";
string[] lines = System.IO.File.ReadAllLines(System.IO.Path.Combine(UnityEngine.Application.dataPath, "../Library/stage_check/routes.txt"));
string[] parts = null;
foreach (string line in lines) { string[] f = line.Split(new char[] { (char)59 }, System.StringSplitOptions.RemoveEmptyEntries); if (f[0] == stage) parts = f; }
if (parts == null) return "no route for " + stage;
System.Globalization.CultureInfo inv = System.Globalization.CultureInfo.InvariantCulture;
int final = int.Parse(parts[1]);
int count = parts.Length - 2;
bool[] spam = new bool[count]; bool[] go = new bool[count]; int[] dir = new int[count]; float[] level = new float[count]; float[] tx = new float[count];
for (int k = 0; k < count; k++)
{
    string[] f = parts[k + 2].Split(',');
    spam[k] = f[0] == "spam";
    go[k] = f[0] == "go";
    dir[k] = int.Parse(f[1]);
    level[k] = float.Parse(f[2], inv);
    tx[k] = spam[k] ? 0f : float.Parse(f[3], inv);
}
int i = 0;
int side = 0;
int last = 1;
bool waitAir = false;
bool wasGrounded = true;
float jumpTime = 0f;
float t0 = UnityEngine.Time.time;
bool done = false;
UnityEditor.SessionState.SetString("mhauto", stage + " start\n");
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
    Vector3 p = c.transform.position;
    if (c.IsInGoal) { done = true; c.SetAutomation(0f); log("GOAL"); return; }
    if (!c.IsAlive) { done = true; log("DEAD"); return; }
    if (UnityEngine.Time.time - t0 > 30f) { done = true; c.SetAutomation(0f); log("TIMEOUT"); return; }
    bool grounded = c.IsGrounded && c.SurfaceNormal.y > 0.5f;
    if (grounded && !wasGrounded) log("landed");
    wasGrounded = grounded;
    if (waitAir)
    {
        // 跳んだ直後は、まだ立っていると出ることがある。離れるのを待つ
        if (!grounded || UnityEngine.Time.time - jumpTime > 0.2f) waitAir = false;
        return;
    }
    if (i >= count) { c.SetAutomation(final); return; }
    if (spam[i])
    {
        c.SetAutomation(dir[i]);
        last = dir[i];
        if (grounded)
        {
            if (Mathf.Abs(p.y - level[i]) < 0.3f) { i++; log("reached level"); }
            else { c.AutomationJump(0f); waitAir = true; jumpTime = UnityEngine.Time.time; }
        }
        return;
    }
    if (!grounded) return;
    if (Mathf.Abs(p.y - level[i]) >= 0.3f)
    {
        c.SetAutomation(last);
        side = 0;
        return;
    }
    int now = p.x < tx[i] ? 1 : -1;
    if (side == 0) side = now;
    if (now != side || Mathf.Abs(p.x - tx[i]) < 0.05f)
    {
        if (go[i]) { c.SetAutomation(0f); log("at " + i); }
        else
        {
            c.SetAutomation(dir[i]);
            c.AutomationJump(0f);
            if (dir[i] != 0) last = dir[i];
            log("jump " + i);
            waitAir = true; jumpTime = UnityEngine.Time.time;
        }
        i++; side = 0;
    }
    else { c.SetAutomation(now); last = now; }
};
UnityEditor.EditorApplication.update += cb;
return "following " + stage + " (" + count + " steps)";
