// 1-4（ゆっくり降りる）を自動操作で確かめる。ゆっくり右へ歩いて落ち、次にゆっくり左へ歩いて落ちる
CharacterBase c = UnityEngine.Object.FindObjectOfType<CharacterBase>();
if (c == null) return "no player";
float startY = c.transform.position.y;
int phase = 0;
float t0 = UnityEngine.Time.time;
UnityEditor.SessionState.SetString("mhauto", "slow drop\n");
UnityEditor.EditorApplication.CallbackFunction cb = null;
cb = delegate
{
    if (!UnityEditor.EditorApplication.isPlaying || c == null) { UnityEditor.EditorApplication.update -= cb; return; }
    float y = c.transform.position.y;
    string where = " p=(" + c.transform.position.x.ToString("F2") + "," + y.ToString("F2") + ")";
    if (c.IsInGoal) { UnityEditor.SessionState.SetString("mhauto", "GOAL" + where); UnityEditor.EditorApplication.update -= cb; return; }
    if (!c.IsAlive) { UnityEditor.SessionState.SetString("mhauto", "DEAD phase " + phase + where); UnityEditor.EditorApplication.update -= cb; return; }
    if (UnityEngine.Time.time - t0 > 20f) { UnityEditor.SessionState.SetString("mhauto", "TIMEOUT phase " + phase + where); c.SetAutomation(0f); UnityEditor.EditorApplication.update -= cb; return; }
    if (phase == 0) { c.SetAutomation(1f, true); if (c.IsGrounded && y < startY - 2f) phase = 1; }
    else if (phase == 1) { c.SetAutomation(-1f, true); }
};
UnityEditor.EditorApplication.update += cb;
return "started";
