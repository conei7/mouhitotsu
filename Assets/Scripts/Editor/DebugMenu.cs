using UnityEditor;

/// <summary>
/// 確認用のメニュー。Editor の中だけで効く
/// </summary>
public static class DebugMenu
{
    private const string AllDoorsPath = "Mouhitotsu/扉をすべて開ける";

    [MenuItem(AllDoorsPath)]
    private static void ToggleAllDoors()
    {
        bool on = !EditorPrefs.GetBool(StageManager.AllDoorsOpenKey, false);
        EditorPrefs.SetBool(StageManager.AllDoorsOpenKey, on);
    }

    [MenuItem(AllDoorsPath, true)]
    private static bool ToggleAllDoorsValidate()
    {
        Menu.SetChecked(AllDoorsPath, EditorPrefs.GetBool(StageManager.AllDoorsOpenKey, false));
        return true;
    }
}
