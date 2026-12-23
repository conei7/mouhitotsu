using UnityEngine;
#if UNITY_WEBGL && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif

/// <summary>
/// ゲームの中で起きたことを、ブラウザのページへ知らせる。
/// 遊びながら点を付けるページ（tools/web/review/play.html）が、クリアした面の★を光らせるのに使う。
/// ブラウザ以外では何もしない
/// </summary>
public static class PageEvents
{
#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")] private static extern void GppPageEvent(string json);
#endif

    [System.Serializable]
    private struct ClearedEvent
    {
        public string type;
        public string id;
        public bool star;
    }

    /// <summary>面をクリアした</summary>
    public static void Cleared(StageData stage, bool star)
    {
        if (stage == null) return;
        Send(JsonUtility.ToJson(new ClearedEvent { type = "cleared", id = stage.id, star = star }));
    }

    private static void Send(string json)
    {
#if UNITY_WEBGL && !UNITY_EDITOR
        GppPageEvent(json);
#endif
    }
}
