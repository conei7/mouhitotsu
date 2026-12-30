using System;
using System.Collections;
using System.Collections.Generic;
using System.Globalization;
using System.IO;
using System.Linq;
using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// <summary>
/// 計算で見つけた手順を、本物の動きで通せるかを確かめる。窓を出さずに面を順に開き、自動操作で遊ぶ。
/// 手順は Library/stage_check/replay.txt（tools/stage_check の sure_replay.py か quick.mjs --sure が書く）。1行が1面で、初めが面の名前。
/// 結果は Library/stage_check/replay.log。全部の面でゴールすれば最後の行が「ALL OK」になり、終了コードは0。
///
/// 使い方: Unity.exe -batchmode -projectPath . -executeMethod StageReplay.RunBatch -logFile replay_unity.log （-quit は付けない）
/// 開いている Editor で1面ずつ見るときは tools/stage_check/stage_replay.sh を使う。動かし方は同じ。
/// 面をクリアした記録は、終わったら元に戻す。
/// </summary>
public static class StageReplay
{
    private const string Pending = "Mouhitotsu.StageReplay";
    private const string Dir = "Library/stage_check";
    private const string PlanPath = Dir + "/replay.txt";
    private const string LogPath = Dir + "/replay.log";
    private const string BackupPath = Dir + "/replay_prefs.txt";

    private static IEnumerator run;
    private static int problems;

    public static void RunBatch()
    {
        EditorSceneManager.OpenScene("Assets/Scenes/TitleScene.unity");
        Directory.CreateDirectory(Dir);
        File.WriteAllText(LogPath, "");
        Backup();
        SessionState.SetBool(Pending + ".mute", EditorUtility.audioMasterMute);
        EditorUtility.audioMasterMute = true;
        SessionState.SetBool(Pending, true);
        EditorApplication.isPlaying = true;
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
                EditorUtility.audioMasterMute = SessionState.GetBool(Pending + ".mute", false);
                if (Application.isBatchMode) EditorApplication.Exit(File.ReadAllText(LogPath).Contains("ALL OK") ? 0 : 1);
            }
        };
    }

    private static void Step()
    {
        bool more = false;
        if (EditorApplication.isPlaying)
        {
            try { more = run.MoveNext(); }
            catch (Exception e) { problems++; Log("NG 止まった: " + e.Message); }
        }
        if (more) return;
        EditorApplication.update -= Step;
        Log(problems == 0 ? "ALL OK" : "SOMETHING FAILED " + problems);
        EditorApplication.isPlaying = false;
    }

    private static IEnumerator Run()
    {
        double limit = Soon(20);
        while (StageDatabase.Instance == null || GameManager.Instance == null || SceneFlow.IsBusy) { if (Late(limit)) { problems++; Log("NG タイトルが始まらない"); yield break; } yield return null; }
        AudioListener.pause = true;
        StageData[] all = Resources.Load<StageCatalog>("StageCatalog").worlds.SelectMany(w => w.stages).ToArray();
        foreach (string line in File.ReadAllLines(PlanPath))
        {
            string[] parts = line.Split(new[] { ';' }, StringSplitOptions.RemoveEmptyEntries);
            if (parts.Length < 2) continue;
            StageData stage = all.FirstOrDefault(s => s.name == parts[0]);
            if (stage == null) { problems++; Log("NG " + parts[0] + " が一覧に無い"); continue; }
            StageManager.GoToStage(stage.id);
            limit = Soon(20);
            CharacterBase player = null;
            while (true)
            {
                if (Late(limit)) break;
                yield return null;
                if (SceneFlow.IsBusy || StageManager.CurrentStageData == null || StageManager.CurrentStageData.id != stage.id) continue;
                player = UnityEngine.Object.FindObjectOfType<CharacterBase>();
                if (player != null && player.IsGrounded && !GameInput.Blocked) break;
            }
            if (player == null) { problems++; Log("NG " + stage.name + " を開けない"); continue; }
            double ready = Soon(0.5);
            while (!Late(ready)) yield return null;
            var replay = new Replay(player, parts.Skip(1).ToArray());
            while (replay.Result == null) { replay.Tick(); yield return null; }
            bool ok = replay.Result.StartsWith("GOAL");
            if (!ok) problems++;
            Log((ok ? "ok " : "NG ") + stage.name + " " + replay.Result);
            foreach (string note in replay.Notes.Take(ok ? 2 : 6)) Log("    " + note);
            // クリアすると場面が変わる。移り終わるまで次の面へ行けない
            double rest = Soon(3);
            while (!Late(rest) || SceneFlow.IsBusy) yield return null;
        }
    }

    /// <summary>1つの面の手順を進める。考え方は tools/stage_check/editor/replay.cs と同じ</summary>
    private class Replay
    {
        private struct Hand { public string kind; public float v, wait, at; public Vector2 from, to; }
        private enum Phase { Ready, Walk, Leave, Land, Rest, Adjust }

        public string Result { get; private set; }
        public readonly List<string> Notes = new List<string>();

        private readonly CharacterBase c;
        private readonly Hand[] hands;
        private readonly float t0 = Time.time;
        private Phase phase = Phase.Ready;
        private int i, retries;
        private float mark, holdUntil, worst, corrDir, bestDist, stepStart = -1f, endUntil = -1f;
        private bool corrected, flipped;

        public Replay(CharacterBase player, string[] steps)
        {
            c = player;
            float F(string s) => float.Parse(s, CultureInfo.InvariantCulture);
            hands = steps.Select(s => s.Split(',')).Select(f => new Hand
            {
                kind = f[0], v = F(f[1]), from = new Vector2(F(f[2]), F(f[3])), to = new Vector2(F(f[4]), F(f[5])), wait = F(f[6]), at = f.Length > 7 ? F(f[7]) : -1f,
            }).ToArray();
        }

        private void End(string result) { Result = result; if (c != null) c.SetAutomation(0f); }

        public void Tick()
        {
            if (c == null) { End("プレイヤーが消えた"); return; }
            Vector2 p = c.transform.position;
            float now = Time.time;
            if (c.IsInGoal) { End("GOAL " + i + "/" + hands.Length + " 手、ずれ最大 " + worst.ToString("F2")); return; }
            if (!c.IsAlive) { End("DEAD " + i + " 手め " + (i < hands.Length ? hands[i].kind : "") + " " + p); return; }
            if (now - t0 > 90f) { End("TIMEOUT " + i + " 手め " + p); return; }
            bool grounded = c.IsGrounded;
            if (phase == Phase.Rest)
            {
                if (now < holdUntil || !grounded) return;
                float drift = Vector2.Distance(p, hands[i].to);
                worst = Mathf.Max(worst, drift);
                if (drift > 0.5f) Notes.Add("ずれ " + drift.ToString("F2") + "（" + i + " 手め " + hands[i].kind + "、着くはず " + hands[i].to + "、実際 " + p + "）");
                i++; phase = Phase.Ready; retries = 0; corrected = false;
            }
            if (i >= hands.Length)
            {
                // 計算では跳んでいる途中でゴールに触れていても、本物は少し手前に降りることがある。最後の向きへ少し歩く
                if (endUntil < 0f) { endUntil = now + 1.5f; c.SetAutomation(hands[hands.Length - 1].v >= 0 ? 1f : -1f); }
                if (now > endUntil) End("ゴールに触れないまま手順が終わった " + p);
                return;
            }
            Hand h = hands[i];
            switch (phase)
            {
                case Phase.Adjust:
                    // 前の手の着地が計算と少しずれた。ゆっくり歩いて、計算上の場所へ寄せてから次の手に移る
                    if (!grounded) { phase = Phase.Ready; return; }
                    float dist = Vector2.Distance(p, h.from);
                    bool stop = dist < 0.03f || now - mark > 2f;
                    if (!stop && dist > bestDist + 0.01f)
                    {
                        if (flipped) stop = true;
                        else { flipped = true; corrDir = -corrDir; bestDist = dist; }
                    }
                    if (stop) { c.SetAutomation(0f); corrected = true; phase = Phase.Ready; return; }
                    bestDist = Mathf.Min(bestDist, dist);
                    c.SetAutomation(corrDir * 0.3f);
                    return;

                case Phase.Ready:
                    if (!grounded) return;
                    // 計算の時間より先に進まない。1手の長さも計算より短くしない（スイッチの待ち時間を計算と合わせる）
                    if (h.at > 0f && now - t0 < h.at) return;
                    if (i > 0 && h.at > 0f && hands[i - 1].at >= 0f && stepStart > 0f && now - stepStart < h.at - hands[i - 1].at) return;
                    float off = Vector2.Distance(p, h.from);
                    if (!corrected && off > 0.04f && off < 1.2f)
                    {
                        phase = Phase.Adjust; mark = now; corrDir = 1f; flipped = false; bestDist = off;
                        c.SetAutomation(corrDir * 0.3f);
                        return;
                    }
                    if (h.kind == "w" || h.kind == "sw")
                    {
                        stepStart = now;
                        if (Vector2.Distance(h.from, h.to) < 0.02f) { phase = Phase.Rest; holdUntil = now + h.wait; return; }
                        c.SetAutomation(h.v, h.kind == "sw"); phase = Phase.Walk; mark = now;
                    }
                    else
                    {
                        if (h.kind == "sjw") c.SetAutomation(h.v, true);
                        else c.SetAutomation(h.kind == "jw" ? h.v : 0f);
                        c.AutomationJump(h.kind == "d" ? h.v : 0f);
                        phase = Phase.Leave; mark = now;
                        if (retries == 0) stepStart = now;
                    }
                    return;

                case Phase.Walk:
                    if (!grounded) { phase = Phase.Land; return; }
                    Vector2 d = (h.to - h.from).normalized;
                    // 短い歩きは、止まる所の手前0.3マスをゆっくり歩く。1コマで0.17マス進むので、足場の端で行き過ぎて落ちる
                    if (h.kind == "w" && Vector2.Distance(h.from, h.to) < 0.8f && -Vector2.Dot(p - h.to, d) < 0.3f) c.SetAutomation(h.v, true);
                    if (Vector2.Dot(p - h.to, d) >= -0.02f || now - mark > (h.kind == "sw" ? 4f : 1.5f)) { c.SetAutomation(0f); phase = Phase.Rest; holdUntil = now + h.wait + 0.05f; }
                    return;

                case Phase.Leave:
                    if (!grounded) { c.SetAutomation(0f); phase = Phase.Land; return; }
                    if (now - mark <= 0.06f) return;
                    c.SetAutomation(0f);   // 跳べていないまま歩き続けると、トゲの手前で跳ぶ手はトゲに入る
                    if (now - mark <= 0.3f) return;
                    // 面に入った直後などは入力が通らないことがあるので、やり直す
                    if (++retries <= 5) phase = Phase.Ready;
                    else { phase = Phase.Rest; holdUntil = now + h.wait + 0.05f; }
                    return;

                case Phase.Land:
                    if (grounded) { c.SetAutomation(0f); phase = Phase.Rest; holdUntil = now + h.wait + 0.1f; }
                    return;
            }
        }
    }

    private static double Soon(double seconds) => EditorApplication.timeSinceStartup + seconds;
    private static bool Late(double limit) => EditorApplication.timeSinceStartup > limit;
    private static void Log(string text) => File.AppendAllText(LogPath, text + "\n");

    // ---- 記録の退避（ChainCheck と同じ考え方）。自動操作でクリアした記録を、遊んだ記録に混ぜない ----

    private static readonly string[] IntKeys = { "CurrentStage", "MaxClearedStage", "LastWorld", "Stat_Jumps", "Stat_Switches", "Stat_Deaths", "Stat_Seconds" };
    private static readonly string[] TextKeys = { "CurrentStageId", "LastPlayedScene" };

    private static IEnumerable<string> StageKeys() =>
        Resources.Load<StageCatalog>("StageCatalog").worlds.SelectMany(w => w.stages).SelectMany(s => new[] { "Cleared_" + s.id, "Star_" + s.id });

    private static void Backup()
    {
        if (File.Exists(BackupPath)) Restore();   // 前の回が途中で切れていたら、先に戻す
        var lines = new List<string>();
        foreach (string key in IntKeys.Concat(StageKeys())) if (PlayerPrefs.HasKey(key)) lines.Add("i\t" + key + "\t" + PlayerPrefs.GetInt(key));
        foreach (string key in TextKeys) if (PlayerPrefs.HasKey(key)) lines.Add("s\t" + key + "\t" + PlayerPrefs.GetString(key));
        File.WriteAllLines(BackupPath, lines);
    }

    private static void Restore()
    {
        if (!File.Exists(BackupPath)) return;
        foreach (string key in IntKeys.Concat(TextKeys).Concat(StageKeys())) PlayerPrefs.DeleteKey(key);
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
