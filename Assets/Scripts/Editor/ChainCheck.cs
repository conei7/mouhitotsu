using System;
using System.Collections;
using System.Collections.Generic;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// 記録の無い状態から終わりの場面まで、つながりが切れないかを確かめる。
/// タイトルの ▶ → 最初の面 → マップ部屋 → 扉 → 面 → …… → 次のワールドの扉 → …… → 最後の面 → 終わりの場面 → マップ部屋。
/// 扉が開いているか・関所が開くか・行き先が合っているかは、ゲームと同じ処理を通して見る。
/// 面のクリアは命令（GameManager.GameClear）で済ませ、扉の前へはプレイヤーを直に置く。
/// 面が解けるかは tools/stage_check の各ワールドのスクリプトで、扉まで歩けるかは hub_world*.py で見る。
///
/// 使い方: TitleScene を開いて、メニュー「Mouhitotsu/つながりを確かめる」。約4分かかる。
/// 結果は Library/stage_check/chain.log。最後の行が「ALL OK」なら通っている。
/// 初めに記録を退避して消し、終わったら元に戻す。途中で再生を止めても戻す。
/// </summary>
public static class ChainCheck
{
    private const string Pending = "Mouhitotsu.ChainCheck";
    private const string Dir = "Library/stage_check";
    private const string LogPath = Dir + "/chain.log";
    private const string BackupPath = Dir + "/chain_prefs.txt";
    private static readonly string[] IntKeys =
    {
        "CurrentStage", "MaxClearedStage", "LastWorld", StageManager.AllDoorsOpenKey,
        "Stat_Jumps", "Stat_Switches", "Stat_Deaths", "Stat_Seconds", "Skin",
    };
    private static readonly string[] TextKeys = { "CurrentStageId", "LastPlayedScene" };

    private static IEnumerator run;
    private static int problems;

    [MenuItem("Mouhitotsu/つながりを確かめる")]
    private static void Begin()
    {
        if (EditorApplication.isPlayingOrWillChangePlaymode) return;
        Directory.CreateDirectory(Dir);
        File.WriteAllText(LogPath, "");
        if (File.Exists(BackupPath)) Restore();   // 前の回が途中で切れていたら、先に戻す
        Backup();
        SessionState.SetBool(Pending, true);
        EditorApplication.isPlaying = true;
    }

    /// <summary>
    /// 窓を出さずに流す。終わったら Editor も閉じる。通れば終了コードは0。-quit は付けない。
    /// Unity.exe -batchmode -projectPath . -executeMethod ChainCheck.RunBatch -logFile chain_unity.log
    /// </summary>
    public static void RunBatch()
    {
        EditorSceneManager.OpenScene("Assets/Scenes/TitleScene.unity");
        // 音は出さない。閉じる前に、Editor の設定を元に戻す
        SessionState.SetBool(Pending + ".mute", EditorUtility.audioMasterMute);
        EditorUtility.audioMasterMute = true;
        Begin();
    }

    [InitializeOnLoadMethod]
    private static void Hook()
    {
        EditorApplication.playModeStateChanged += state =>
        {
            if (!SessionState.GetBool(Pending, false)) return;
            if (state == PlayModeStateChange.EnteredPlayMode)
            {
                problems = 0;
                run = Run();
                EditorApplication.update += Step;
            }
            else if (state == PlayModeStateChange.EnteredEditMode)
            {
                SessionState.SetBool(Pending, false);
                Restore();
                if (Application.isBatchMode)
                {
                    EditorUtility.audioMasterMute = SessionState.GetBool(Pending + ".mute", false);
                    EditorApplication.Exit(File.ReadAllText(LogPath).Contains("ALL OK") ? 0 : 1);
                }
            }
        };
    }

    private static void Step()
    {
        bool more = false;
        if (EditorApplication.isPlaying)
        {
            try { more = run.MoveNext(); }
            catch (Exception e) { Problem("止まった: " + e.Message); }
        }
        if (more) return;
        EditorApplication.update -= Step;
        Time.timeScale = 1f;
        Log(problems == 0 ? "ALL OK" : "SOMETHING FAILED " + problems);
        EditorApplication.isPlaying = false;
    }

    private static IEnumerator Run()
    {
        double limit = Soon(20);
        while (StageDatabase.Instance == null || GameManager.Instance == null || SceneFlow.IsBusy) { if (Late(limit)) { Problem("タイトルが始まらない"); yield break; } yield return null; }
        StageDatabase database = StageDatabase.Instance;
        AudioListener.pause = true;

        int lastWorld = database.WorldCount;
        while (lastWorld > 0 && database.GetHubStage(lastWorld) == null) lastWorld--;
        List<StageData> first = database.GetDoorStages(1);
        Log("ワールド " + lastWorld + "、面 " + Enumerable.Range(1, lastWorld).Sum(w => database.GetDoorStages(w).Count));

        // 記録が無ければ、▶ で最初の面が始まる
        UnityEngine.Object.FindObjectOfType<TitleButton>().OnStartClick();
        limit = Soon(15);
        while (!InStage(first[0])) { if (Late(limit)) { Problem("▶ で " + first[0].name + " が始まらない"); yield break; } yield return null; }
        Log("title -> " + first[0].name);

        for (int world = 1; world <= lastWorld; world++)
        {
            List<StageData> stages = database.GetDoorStages(world);
            for (int i = 0; i < stages.Count; i++)
            {
                StageData stage = stages[i];
                if (world > 1 || i > 0)
                {
                    StageDoor door = Doors().FirstOrDefault(d => d.StageNumber == stage.stageNumber);
                    if (door == null) { Problem(stage.name + " の扉が無い"); yield break; }
                    limit = Soon(15);
                    while (door.Locked || GameInput.Blocked) { if (Late(limit)) { Problem(stage.name + " の扉が開かない"); yield break; } yield return null; }
                    limit = Soon(15);
                    while (!InStage(stage))
                    {
                        if (Late(limit)) { Problem(stage.name + " に扉から入れない"); yield break; }
                        PushDoor(door);
                        yield return null;
                    }
                }

                Time.timeScale = 3f;
                GameManager.Instance.GameClear();

                bool final = world == lastWorld && i == stages.Count - 1;
                limit = Soon(20);
                if (final)
                {
                    while (SceneManager.GetActiveScene().name != StageManager.ENDING_SCENE || SceneFlow.IsBusy) { if (Late(limit)) { Problem("終わりの場面へ行かない"); yield break; } yield return null; }
                    Log(stage.name + " -> ending");
                    EndingScreen ending = UnityEngine.Object.FindObjectOfType<EndingScreen>();
                    double show = Soon(12);   // 飛ばさずに最後まで出るのを待つ
                    while (!Late(show)) yield return null;
                    limit = Soon(10);
                    while (!InHub(world)) { if (Late(limit)) { Problem("終わりの場面から部屋へ戻らない"); yield break; } if (ending != null) ending.Press(); yield return null; }
                    Log("ending -> World " + world);
                    continue;
                }

                while (!InHub(world)) { if (Late(limit)) { Problem(stage.name + " をクリアしても部屋へ戻らない"); yield break; } yield return null; }
                Time.timeScale = 3f;
                StageDoor back = Doors().FirstOrDefault(d => d.StageNumber == stage.stageNumber);
                CharacterBase player = UnityEngine.Object.FindObjectOfType<CharacterBase>();
                float gap = back != null && player != null ? Vector2.Distance(back.transform.position, player.transform.position) : 99f;
                if (gap > 1.5f) Problem(stage.name + " の扉の前に戻らない（" + gap.ToString("F1") + "マス）");

                bool half = StageManager.IsWorldHalfCleared(stages);
                StageDoor next = Doors().FirstOrDefault(d => d.LinkDelta > 0 && d.gameObject.activeInHierarchy);
                if (half)
                {
                    limit = Soon(15);
                    while (GameInput.Blocked || UnityEngine.Object.FindObjectOfType<WorldGate>() != null || (next != null && next.Locked))
                    {
                        if (Late(limit)) { Problem(stage.name + " の後、半分クリアしたのに関所か次の扉が開かない"); break; }
                        yield return null;
                    }
                }
                else if (next != null && !next.Locked) Problem(stage.name + " の後、半分より前に次の扉が開いている");
                Log(stage.name + " -> World " + world + (half ? " 関所 開" : ""));
            }

            if (world == lastWorld) break;
            StageDoor link = Doors().FirstOrDefault(d => d.LinkDelta > 0 && d.gameObject.activeInHierarchy);
            if (link == null) { Problem("World " + world + " に次のワールドの扉が無い"); yield break; }
            limit = Soon(15);
            while (!InHub(world + 1)) { if (Late(limit)) { Problem("World " + (world + 1) + " へ行けない"); yield break; } PushDoor(link); yield return null; }
            Log("World " + world + " -> World " + (world + 1));
        }

        PlayerStats.CountClears(out int cleared, out int total);
        if (cleared != total) Problem("クリアの数が合わない");
        Log("クリア " + cleared + "/" + total);
    }

    private static StageDoor[] Doors() => UnityEngine.Object.FindObjectsOfType<StageDoor>();

    private static bool InStage(StageData stage) => !SceneFlow.IsBusy && !StageManager.IsInHub && StageManager.CurrentStageData != null
        && StageManager.CurrentStageData.id == stage.id && UnityEngine.Object.FindObjectOfType<CharacterBase>() != null;

    private static bool InHub(int world) => !SceneFlow.IsBusy && StageManager.IsInHub && StageManager.CurrentWorld == world
        && SceneManager.GetActiveScene().name == "GameScene" && Doors().Length > 0;

    /// <summary>扉の前に立たせて、入るボタンを押す</summary>
    private static void PushDoor(StageDoor door)
    {
        if (door == null || SceneFlow.IsBusy || GameInput.Blocked) return;
        CharacterBase player = UnityEngine.Object.FindObjectOfType<CharacterBase>();
        if (player == null) return;
        if (StageDoor.Active != door) player.transform.position = door.transform.position;
        else GameInput.PressNextFrame(GameInput.Action.Door);
    }

    private static double Soon(double seconds) => EditorApplication.timeSinceStartup + seconds;
    private static bool Late(double limit) => EditorApplication.timeSinceStartup > limit;
    private static void Log(string text) => File.AppendAllText(LogPath, text + "\n");
    private static void Problem(string text) { problems++; Log("NG " + text); }

    // ---- 記録の退避 ----

    private static IEnumerable<string> StageKeys()
    {
        StageCatalog catalog = Resources.Load<StageCatalog>("StageCatalog");
        foreach (string id in catalog.worlds.SelectMany(w => w.stages).Select(s => s.id))
        {
            yield return "Cleared_" + id;
            yield return "Star_" + id;
        }
    }

    private static void Backup()
    {
        var lines = new List<string>();
        foreach (string key in IntKeys.Concat(StageKeys())) if (PlayerPrefs.HasKey(key)) lines.Add("i\t" + key + "\t" + PlayerPrefs.GetInt(key));
        foreach (string key in TextKeys) if (PlayerPrefs.HasKey(key)) lines.Add("s\t" + key + "\t" + PlayerPrefs.GetString(key));
        File.WriteAllLines(BackupPath, lines);
        Clear();
    }

    private static void Clear()
    {
        foreach (string key in IntKeys.Concat(TextKeys).Concat(StageKeys())) PlayerPrefs.DeleteKey(key);
        PlayerPrefs.Save();
    }

    private static void Restore()
    {
        if (!File.Exists(BackupPath)) return;
        Clear();
        foreach (string line in File.ReadAllLines(BackupPath))
        {
            string[] f = line.Split('\t');
            if (f[0] == "i") PlayerPrefs.SetInt(f[1], int.Parse(f[2]));
            else PlayerPrefs.SetString(f[1], f[2]);
        }
        PlayerPrefs.Save();
        File.Delete(BackupPath);
    }
}
