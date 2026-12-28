using UnityEngine;

/// <summary>
/// 確認用の働きを使えるか。Editor ではいつも使える。公開したゲームでは、ページの URL に ?debug=1 を付けたときだけ使える。
/// 使えるのは、F2（扉を全部開ける）・F4（なめらかに描く試し）・面の一覧に本編の外の面も出すこと
/// </summary>
public static class DebugMode
{
    private static bool requested;

    public static bool Enabled => Application.isEditor || requested;

    public static void Request(bool on) { requested = on; }
}
