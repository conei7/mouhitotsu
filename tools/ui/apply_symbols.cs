// シーンの文字を、言葉から番号・記号・キーの絵に置き換える（docs/decisions/2026-12-02-画面に言葉を出さない.md）。
// 使い方: C:/Dev/Unity/tools/umcp -i mouhitotsu code execute -f tools/ui/apply_symbols.cs
// 書き方は Assets/Scripts/UI/UiText.cs。[R] はキーの絵、{restart} は絵になる。何度実行しても同じ結果になる。
var table = new System.Collections.Generic.Dictionary<string, string[][]>
{
    ["Assets/Scenes/TitleScene.unity"] = new[]
    {
        new[] { "Canvas/StartButton/Text (TMP)", "▶" },
        new[] { "Canvas/StageSelectButton/Text (TMP)", "Stages" },
        new[] { "Canvas/MapEditorButton/Text (TMP)", "Editor" },
        new[] { "Canvas/SettingsButton/Text (TMP)", "{gear}" },
        new[] { "Canvas/ControlsText", "[A] [D] ←→      [Space] ↑      [R] {restart}" },
        new[] { "Canvas/SettingsPanel/MasterLabel", "Master 100%" },
        new[] { "Canvas/SettingsPanel/BGMLabel", "Music 70%" },
        new[] { "Canvas/SettingsPanel/SFXLabel", "Sound 100%" },
    },
    ["Assets/Scenes/GameScene.unity"] = new[]
    {
        new[] { "Canvas/TouchControls/Panel/Retry/Label", "{restart}" },
        new[] { "Canvas/TouchControls/Panel/HubOnly/Door/Label", "{door}" },
        new[] { "Canvas/TouchControls/Panel/Overview/Label", "{overview}" },
        new[] { "Canvas/TouchControls/Panel/Jump/Label", "↑" },
        new[] { "Canvas/TouchControls/Panel/Slow/Label", "Slow" },
        new[] { "Canvas/TouchControls/Panel/Pause/Label", "{pause}" },
        new[] { "Canvas/PauseMenu/Panel/Title", "{pause}" },
        new[] { "Canvas/PauseMenu/Panel/Buttons/ResumeButton/Text", "▶" },
        new[] { "Canvas/PauseMenu/Panel/Buttons/RetryButton/Text", "{restart}" },
        new[] { "Canvas/PauseMenu/Panel/Buttons/HubButton/Text", "{home}" },
        new[] { "Canvas/PauseMenu/Panel/Buttons/TitleButton/Text", "Title" },
        new[] { "Canvas/PauseMenu/Panel/Controls", "[A] [D] ←→      [Space] ↑      [R] {restart}      [Esc] ▶" },
        new[] { "Canvas/StageHud/RetryHint", "[R] {restart}" },
        new[] { "Canvas/StageHud/HintText", "[Space] ↑" },
    },
    ["Assets/Scenes/ClearScene.unity"] = new[]
    {
        new[] { "Canvas/ClearText", "★" },
        new[] { "Canvas/RetryButton/Text (TMP)", "{restart}" },
        new[] { "Canvas/NextStageButton/Text (TMP)", "▶" },
        new[] { "Canvas/TitleButton/Text (TMP)", "{home}" },
    },
    ["Assets/Scenes/StageSelectScene.unity"] = new[]
    {
        new[] { "Canvas/BackButton/Text (TMP)", "◀" },
        new[] { "Canvas/TitleText", "Stages" },
    },
};

if (UnityEditor.EditorApplication.isPlaying) return "stop play mode first";
var active = UnityEngine.SceneManagement.SceneManager.GetActiveScene();
if (active.isDirty) return "active scene has unsaved changes: " + active.path;
string back = active.path;
var log = new System.Text.StringBuilder();
foreach (var pair in table)
{
    var scene = UnityEditor.SceneManagement.EditorSceneManager.OpenScene(pair.Key, UnityEditor.SceneManagement.OpenSceneMode.Single);
    int changed = 0;
    foreach (var row in pair.Value)
    {
        string path = row[0];
        int slash = path.IndexOf('/');
        string rootName = slash < 0 ? path : path.Substring(0, slash);
        UnityEngine.Transform target = null;
        foreach (var root in scene.GetRootGameObjects())
        {
            if (root.name != rootName) continue;
            target = slash < 0 ? root.transform : root.transform.Find(path.Substring(slash + 1));
            if (target != null) break;
        }
        if (target == null) { log.Append("NOT FOUND ").Append(pair.Key).Append(' ').Append(path).Append('\n'); continue; }
        var text = target.GetComponent<TMPro.TMP_Text>();
        if (text == null) { log.Append("NO TEXT ").Append(path).Append('\n'); continue; }
        string value = UiText.Format(row[1]);
        if (text.text == value) continue;
        UnityEditor.Undo.RecordObject(text, "symbols");
        text.text = value;
        text.richText = true;
        UnityEditor.EditorUtility.SetDirty(text);
        changed++;
    }
    if (changed > 0)
    {
        UnityEditor.SceneManagement.EditorSceneManager.MarkSceneDirty(scene);
        UnityEditor.SceneManagement.EditorSceneManager.SaveScene(scene);
    }
    log.Append(System.IO.Path.GetFileNameWithoutExtension(pair.Key)).Append(": ").Append(changed).Append(" changed\n");
}
if (!string.IsNullOrEmpty(back)) UnityEditor.SceneManagement.EditorSceneManager.OpenScene(back, UnityEditor.SceneManagement.OpenSceneMode.Single);
return log.ToString();
