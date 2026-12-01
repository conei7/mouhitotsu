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
        StageManager.AllDoorsOpen = !StageManager.AllDoorsOpen;
    }

    [MenuItem(AllDoorsPath, true)]
    private static bool ToggleAllDoorsValidate()
    {
        Menu.SetChecked(AllDoorsPath, StageManager.AllDoorsOpen);
        return true;
    }
}
