using UnityEngine;

/// <summary>
/// 遊んだ記録の数（跳んだ回数・重力スイッチを切り替えた回数・やられた回数・遊んだ時間）。PlayerPrefs に入れる。
/// エディタのテストプレイ（Unity の中のエディタとブラウザのエディタ）は数えない
/// </summary>
public static class PlayerStats
{
    public enum Kind { Jumps, Switches, Deaths, Seconds }

    private static readonly string[] Keys = { "Stat_Jumps", "Stat_Switches", "Stat_Deaths", "Stat_Seconds" };

    // ブラウザでは Save のたびに IndexedDB へ書くので、時間は少しためてから書く
    private const float SaveInterval = 30f;

    private static float pendingSeconds;
    private static float sinceSave;

    private static bool Counting => !StageManager.IsEditorTestPlay && !StageManager.IsWebTestPlay;

    public static int Get(Kind kind) => PlayerPrefs.GetInt(Keys[(int)kind], 0);

    public static void Add(Kind kind, int amount = 1)
    {
        if (!Counting) return;
        string key = Keys[(int)kind];
        PlayerPrefs.SetInt(key, PlayerPrefs.GetInt(key, 0) + amount);
    }

    /// <summary>面かマップ部屋で動いている間、毎コマ呼ぶ。止めている間（ポーズ）は呼ばない</summary>
    public static void Tick(float deltaTime)
    {
        if (!Counting || deltaTime <= 0f) return;
        pendingSeconds += deltaTime;
        if (pendingSeconds >= 1f)
        {
            int whole = Mathf.FloorToInt(pendingSeconds);
            pendingSeconds -= whole;
            Add(Kind.Seconds, whole);
        }

        sinceSave += deltaTime;
        if (sinceSave >= SaveInterval) Save();
    }

    public static void Save()
    {
        sinceSave = 0f;
        PlayerPrefs.Save();
    }

    /// <summary>クリアした面の数と面の数。マップ部屋と、ワールドに入っていない以前のステージと、扉の無い候補の面は数えない</summary>
    public static void CountClears(out int cleared, out int total)
    {
        cleared = 0;
        total = 0;
        if (StageDatabase.Instance == null) return;
        foreach (StageData stage in StageDatabase.Instance.GetBuiltInStages())
        {
            if (stage.isHub || stage.world <= 0 || !StageDatabase.Instance.HasDoor(stage)) continue;
            total++;
            if (StageManager.IsCleared(stage)) cleared++;
        }
    }

    /// <summary>星のある面の数。扉の無い候補の面は数えない</summary>
    public static int StarStages()
    {
        int n = 0;
        if (StageDatabase.Instance == null) return 0;
        foreach (StageData stage in StageDatabase.Instance.GetBuiltInStages())
        {
            if (StageManager.HasStar(stage) && StageDatabase.Instance.HasDoor(stage)) n++;
        }
        return n;
    }

    /// <summary>秒を「時:分:秒」にする。1時間に満たないときは「分:秒」</summary>
    public static string FormatTime(int seconds)
    {
        int h = seconds / 3600;
        int m = seconds / 60 % 60;
        int s = seconds % 60;
        return h > 0 ? $"{h}:{m:00}:{s:00}" : $"{m}:{s:00}";
    }
}
