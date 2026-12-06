using UnityEngine;

/// <summary>
/// 前の版で付けた記録（PlayerPrefs）を、いまの面の ID に移す。起動したときに一度だけ動く。
/// 2026-12-06: ワールドを5つにまとめた。ワールド6・7・8 を 3・4・5 にし、ボタンだけのワールド4を並びから外した
/// </summary>
public static class SaveMigration
{
    private const string VersionKey = "Mouhitotsu.SaveVersion";
    private const int Current = 2;
    private const int MaxStage = 30;
    private static readonly string[] Prefixes = { "Cleared_", "Star_" };

    [RuntimeInitializeOnLoadMethod(RuntimeInitializeLoadType.BeforeSceneLoad)]
    private static void RunOnStart()
    {
        Run();
    }

    /// <summary>
    /// 記録を移す。移し終えていれば何もしない
    /// </summary>
    public static void Run()
    {
        if (PlayerPrefs.GetInt(VersionKey, 1) >= Current) return;
        ToFiveWorlds();
        PlayerPrefs.SetInt(VersionKey, Current);
        PlayerPrefs.Save();
    }

    private static string Id(int world, int n) => $"w{world}_{world}_{n}";

    private static void ToFiveWorlds()
    {
        int[] from = { 6, 7, 8 };
        int[] to = { 3, 4, 5 };

        // 先に読んでおく。新しいワールド4の ID は、外したワールド4の ID と同じ形なので、消してから書く
        var values = new int[from.Length, Prefixes.Length, MaxStage + 1];
        for (int w = 0; w < from.Length; w++)
            for (int p = 0; p < Prefixes.Length; p++)
                for (int n = 1; n <= MaxStage; n++)
                    values[w, p, n] = PlayerPrefs.GetInt(Prefixes[p] + Id(from[w], n), 0);

        foreach (int world in new[] { 3, 4, 5, 6, 7, 8 })
            foreach (string prefix in Prefixes)
                for (int n = 1; n <= MaxStage; n++)
                    PlayerPrefs.DeleteKey(prefix + Id(world, n));

        for (int w = 0; w < from.Length; w++)
            for (int p = 0; p < Prefixes.Length; p++)
                for (int n = 1; n <= MaxStage; n++)
                    if (values[w, p, n] != 0) PlayerPrefs.SetInt(Prefixes[p] + Id(to[w], n), values[w, p, n]);

        // 最後に入ったワールドは並びの順番で覚えている。前の並びは 1, 2, 4, 6, 7, 8
        const string lastWorldKey = "LastWorld";
        if (PlayerPrefs.HasKey(lastWorldKey))
        {
            int[] order = { 0, 1, 2, 2, 3, 4, 5 };
            int last = PlayerPrefs.GetInt(lastWorldKey, 1);
            PlayerPrefs.SetInt(lastWorldKey, last >= 1 && last < order.Length ? order[last] : 1);
        }
    }
}
