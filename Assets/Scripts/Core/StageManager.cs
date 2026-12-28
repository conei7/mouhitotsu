using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// ステージ管理 - ステージの進行状況を管理
/// 動的マップ生成システム対応
/// </summary>
public static class StageManager
{
    private const string CURRENT_STAGE_KEY = "CurrentStage";
    private const string CURRENT_STAGE_ID_KEY = "CurrentStageId";
    private const string MAX_CLEARED_STAGE_KEY = "MaxClearedStage";
    private const string LAST_PLAYED_SCENE_KEY = "LastPlayedScene";

    /// <summary>
    /// エディタのテストプレイ中かどうか
    /// </summary>
    public static bool IsEditorTestPlay { get; set; }

    /// <summary>ブラウザのエディタから渡された面を試している間は true。クリアすると同じ面をやり直す</summary>
    public static bool IsWebTestPlay { get; set; }

    /// <summary>
    /// 動的生成用のゲームシーン名
    /// </summary>
    public const string GAME_SCENE = "GameScene";

    /// <summary>
    /// マップ部屋に戻ったとき、どの面の扉の前に立たせるか
    /// </summary>
    public static int HubReturnStage { get; set; }

    /// <summary>
    /// クリアして部屋へ戻ってきた面の番号。部屋が演出に使ったら 0 に戻す
    /// </summary>
    public static int JustClearedStage { get; set; }

    /// <summary>
    /// そのクリアが初めてだったか。初めてなら部屋で次の扉が開く
    /// </summary>
    public static bool JustClearedFirstTime { get; set; }

    /// <summary>
    /// クリアしたらマップ部屋へ戻る面かどうか。マップ部屋のあるワールドの面はそうする
    /// </summary>
    public static bool ReturnsToHubOnClear =>
        CurrentStageData != null && CurrentStageData.isBuiltIn && !CurrentStageData.isHub
        && CurrentStageData.world > 0 && StageDatabase.Instance != null
        && StageDatabase.Instance.GetHubStage(CurrentStageData.world) != null;

    /// <summary>
    /// 扉が開いているか。初めの2つは開いている。あとは、手前の2面のどちらかをクリアすると開く。
    /// 1面だけ飛ばせるので、1つの面で止まっても先へ進める。
    /// index は部屋の中の並び順（0から）。面の数と同じ値なら、次のワールドへの扉
    /// </summary>
    /// <summary>
    /// 確認用。Editor のメニュー「Mouhitotsu/扉をすべて開ける」か、プレイ中の F2 で切り替える
    /// </summary>
    public static bool AllDoorsOpen
    {
        // 前に F2 で開けたままの記録があっても、確認用の働きを使わないときは効かせない
        get => DebugMode.Enabled && PlayerPrefs.GetInt(AllDoorsOpenKey, 0) == 1;
        set
        {
            PlayerPrefs.SetInt(AllDoorsOpenKey, value ? 1 : 0);
            PlayerPrefs.Save();
        }
    }

    public const string AllDoorsOpenKey = "Mouhitotsu.AllDoorsOpen";

    /// <summary>
    /// そのワールドの面を半分（端数は切り上げ）クリアしたか。次のワールドへの扉と関所（=）が開く。
    /// ignore に渡した面は、クリアしていないものとして数える（いまのクリアで開いたかを見るのに使う）
    /// </summary>
    public static bool IsWorldHalfCleared(System.Collections.Generic.List<StageData> stages, StageData ignore = null)
    {
        if (AllDoorsOpen) return true;
        if (stages == null || stages.Count == 0) return false;
        int cleared = 0;
        foreach (StageData stage in stages)
            if (stage != ignore && IsCleared(stage)) cleared++;
        return cleared * 2 >= stages.Count;
    }

    public static bool IsDoorOpen(System.Collections.Generic.List<StageData> stages, int index, StageData ignore = null)
    {
        if (index < 2 || AllDoorsOpen) return true;
        for (int back = 1; back <= 2; back++)
        {
            int i = index - back;
            if (i < 0 || i >= stages.Count) continue;
            if (stages[i] != ignore && IsCleared(stages[i])) return true;
        }
        return false;
    }

    /// <summary>
    /// 今いるのがマップ部屋かどうか
    /// </summary>
    public static bool IsInHub => CurrentStageData != null && CurrentStageData.isHub;

    /// <summary>
    /// マップ部屋へ移動する。マップ部屋が無ければステージ選択の画面へ
    /// </summary>
    public static void GoToHub()
    {
        GoToHub(CurrentWorld);
    }

    /// <summary>
    /// 面の一覧（StageSelectScene）から入った面かどうか。クリアしたときやポーズの戻るで、マップ部屋でなく一覧へ戻る。
    /// 扉やタイトルの ▶ から入ったときは false にする（2026-12-11 に作者に頼まれた。通しで確かめるのが大変だった）
    /// </summary>
    public static bool FromList { get; private set; }

    /// <summary>一覧から面に入る。クリアすると一覧へ戻る</summary>
    public static void GoToStageFromList(StageData stageData)
    {
        GoToStage(stageData);
        FromList = true;
    }

    /// <summary>面から戻る先。一覧から入った面なら一覧、ほかはマップ部屋</summary>
    public static void GoBack()
    {
        if (FromList) SceneFlow.Load(STAGE_LIST_SCENE);
        else GoToHub();
    }

    public const string STAGE_LIST_SCENE = "StageSelectScene";

    /// <summary>終わりの場面（EndingScreen）</summary>
    public const string ENDING_SCENE = "EndingScene";

    /// <summary>
    /// 本体の最後の面か。マップ部屋のあるいちばん後ろのワールドの、扉のある最後の面。
    /// マップ部屋の無いワールド（AI の案を並べた所）は数えない。面を足しても外しても、並びから決まる
    /// </summary>
    public static bool IsFinalStage(StageData stage)
    {
        StageDatabase database = StageDatabase.Instance;
        if (stage == null || stage.isHub || database == null) return false;
        int last = database.WorldCount;
        while (last > 0 && database.GetHubStage(last) == null) last--;
        if (last < 1 || stage.world != last) return false;
        System.Collections.Generic.List<StageData> stages = database.GetDoorStages(last);
        return stages.Count > 0 && stages[stages.Count - 1].id == stage.id;
    }

    private const string LAST_WORLD_KEY = "LastWorld";

    /// <summary>
    /// 今いるワールド（1から）。最後に入ったマップ部屋か面のワールドを覚えておく
    /// </summary>
    public static int CurrentWorld
    {
        get => Mathf.Max(1, PlayerPrefs.GetInt(LAST_WORLD_KEY, 1));
        private set
        {
            PlayerPrefs.SetInt(LAST_WORLD_KEY, Mathf.Max(1, value));
            PlayerPrefs.Save();
        }
    }

    /// <summary>
    /// そのワールドのマップ部屋へ移動する
    /// </summary>
    public static void GoToHub(int world)
    {
        FromList = false;
        StageData hub = StageDatabase.Instance != null ? StageDatabase.Instance.GetHubStage(world) : null;
        if (hub == null && world != 1 && StageDatabase.Instance != null)
        {
            world = 1;
            hub = StageDatabase.Instance.GetHubStage(world);
        }
        if (hub == null)
        {
            SceneFlow.Load(STAGE_LIST_SCENE);
            return;
        }

        // 別のワールドから来たときは、前の面の扉ではなく部屋の入口に立たせる
        if (world != CurrentWorld) HubReturnStage = 0;
        CurrentWorld = world;
        CurrentStageData = hub;
        SceneFlow.Load(GAME_SCENE);
    }

    /// <summary>
    /// 現在のステージID（動的生成用）
    /// </summary>
    public static string CurrentStageId
    {
        get => PlayerPrefs.GetString(CURRENT_STAGE_ID_KEY, "stage_001");
        set
        {
            PlayerPrefs.SetString(CURRENT_STAGE_ID_KEY, value);
            PlayerPrefs.Save();
        }
    }

    /// <summary>
    /// 現在のステージデータ（メモリ上にキャッシュ）
    /// </summary>
    public static StageData CurrentStageData { get; set; }

    /// <summary>
    /// 最後にプレイしたシーン名（GameOver/Clear画面からのリトライ用）
    /// </summary>
    public static string LastPlayedScene
    {
        get => PlayerPrefs.GetString(LAST_PLAYED_SCENE_KEY, GAME_SCENE);
        set
        {
            PlayerPrefs.SetString(LAST_PLAYED_SCENE_KEY, value);
            PlayerPrefs.Save();
        }
    }

    /// <summary>
    /// 現在のステージ番号（1から開始）- レガシー互換用
    /// </summary>
    public static int CurrentStage
    {
        get => PlayerPrefs.GetInt(CURRENT_STAGE_KEY, 1);
        set => PlayerPrefs.SetInt(CURRENT_STAGE_KEY, value);
    }

    /// <summary>
    /// クリア済みの最大ステージ番号
    /// </summary>
    public static int MaxClearedStage
    {
        get => PlayerPrefs.GetInt(MAX_CLEARED_STAGE_KEY, 0);
        set
        {
            PlayerPrefs.SetInt(MAX_CLEARED_STAGE_KEY, value);
            PlayerPrefs.Save();
        }
    }

    /// <summary>
    /// ステージシーン名のプレフィックス - レガシー互換用
    /// </summary>
    public const string STAGE_PREFIX = "Stage";

    /// <summary>
    /// 総ステージ数（Build Settingsに登録されているステージ数）- レガシー互換用
    /// </summary>
    public static int TotalStages { get; set; } = 5;

    /// <summary>
    /// ステージ番号からシーン名を取得 - レガシー互換用
    /// </summary>
    public static string GetStageSceneName(int stageNumber)
    {
        return $"{STAGE_PREFIX}{stageNumber}";
    }

    /// <summary>
    /// 現在のステージをクリア
    /// </summary>
    private const string CLEARED_PREFIX = "Cleared_";

    /// <summary>
    /// その面をクリアしたことがあるか。面ごとに覚えておく（好きな順で遊べるため）
    /// </summary>
    public static bool IsCleared(StageData stage)
    {
        return stage != null && !string.IsNullOrEmpty(stage.id)
            && PlayerPrefs.GetInt(CLEARED_PREFIX + stage.id, 0) == 1;
    }

    private const string STAR_PREFIX = "Star_";

    /// <summary>その面に、取らなくてもよい星（*）があるか</summary>
    public static bool HasStar(StageData stage)
    {
        if (stage == null || stage.isHub) return false;
        string text = stage.GetResolvedMapText();
        return !string.IsNullOrEmpty(text) && text.IndexOf('*') >= 0;
    }

    /// <summary>その面を、星を全部取ってクリアしたことがあるか</summary>
    public static bool IsStarCollected(StageData stage)
    {
        return stage != null && !string.IsNullOrEmpty(stage.id)
            && PlayerPrefs.GetInt(STAR_PREFIX + stage.id, 0) == 1;
    }

    public static void ClearCurrentStage()
    {
        if (CurrentStageData != null && !CurrentStageData.isHub && !string.IsNullOrEmpty(CurrentStageData.id))
        {
            JustClearedStage = CurrentStageData.stageNumber;
            JustClearedFirstTime = !IsCleared(CurrentStageData);
            PlayerPrefs.SetInt(CLEARED_PREFIX + CurrentStageData.id, 1);
            // 星を全部取ってゴールしたら、星も覚える。取らずにクリアしても、前に取った記録は消さない
            if (StarPickup.AllCollected) PlayerPrefs.SetInt(STAR_PREFIX + CurrentStageData.id, 1);
            PlayerPrefs.Save();
        }

        if (CurrentStageData != null && CurrentStageData.isBuiltIn)
        {
            if (CurrentStageData.stageNumber > MaxClearedStage)
            {
                MaxClearedStage = CurrentStageData.stageNumber;
            }
        }
        else if (CurrentStage > MaxClearedStage)
        {
            MaxClearedStage = CurrentStage;
        }
    }

    /// <summary>
    /// 次のステージがあるか（動的生成版）
    /// </summary>
    public static bool HasNextStage()
    {
        if (CurrentStageData != null && CurrentStageData.isBuiltIn && StageDatabase.Instance != null)
        {
            var nextStage = StageDatabase.Instance.GetNextBuiltInStage(CurrentStageData.id);
            return nextStage != null;
        }
        return CurrentStage < TotalStages;
    }

    /// <summary>
    /// 次のステージへ進む（動的生成版）
    /// </summary>
    public static void GoToNextStage()
    {
        if (CurrentStageData != null && CurrentStageData.isBuiltIn && StageDatabase.Instance != null)
        {
            var nextStage = StageDatabase.Instance.GetNextBuiltInStage(CurrentStageData.id);
            if (nextStage != null)
            {
                GoToStage(nextStage);
                return;
            }
        }

        // レガシー互換
        if (HasNextStage())
        {
            CurrentStage++;
            SceneFlow.Load(GetStageSceneName(CurrentStage));
        }
    }

    /// <summary>
    /// 現在のステージをリトライ
    /// </summary>
    public static void RetryCurrentStage()
    {
        // 動的生成の場合はGameSceneをリロード
        if (CurrentStageData != null)
        {
            SceneFlow.Load(GAME_SCENE, true);
        }
        else
        {
            SceneFlow.Load(LastPlayedScene, true);
        }
    }

    /// <summary>
    /// 現在のステージをリトライ
    /// </summary>
    public static void Retry()
    {
        RetryCurrentStage();
    }

    /// <summary>
    /// ステージIDでステージへ移動（動的生成版）
    /// </summary>
    public static void GoToStage(string stageId)
    {
        if (StageDatabase.Instance != null)
        {
            var stageData = StageDatabase.Instance.GetStage(stageId);
            if (stageData != null)
            {
                GoToStage(stageData);
                return;
            }
        }

        Debug.LogError($"Stage not found: {stageId}");
    }

    /// <summary>
    /// ステージデータでステージへ移動（動的生成版）
    /// </summary>
    public static void GoToStage(StageData stageData)
    {
        FromList = false;
        // マップ部屋から面に入るときは、部屋の仕掛けの状態を覚えておく。同じ扉へ戻ったときに戻す
        if (IsInHub && stageData.isBuiltIn) HubMemory.Remember(CurrentStageData.world, stageData.stageNumber);
        CurrentStageId = stageData.id;
        CurrentStageData = stageData;
        CurrentStage = stageData.stageNumber;
        if (stageData.isBuiltIn) HubReturnStage = stageData.stageNumber;
        // マップ部屋の無いワールド（パーツ置き場など）は覚えない。覚えると、次の ▶ がワールド1へ戻る
        if (stageData.world > 0 && StageDatabase.Instance != null && StageDatabase.Instance.GetHubStage(stageData.world) != null)
            CurrentWorld = stageData.world;
        SceneFlow.Load(GAME_SCENE);
    }

    /// <summary>
    /// 特定のステージへ移動 - レガシー互換用
    /// </summary>
    public static void GoToStage(int stageNumber)
    {
        // 動的生成版を優先
        if (StageDatabase.Instance != null)
        {
            var stages = StageDatabase.Instance.GetBuiltInStages();
            var stage = stages.Find(s => s.stageNumber == stageNumber);
            if (stage != null)
            {
                GoToStage(stage);
                return;
            }
        }

        // レガシー互換
        if (stageNumber >= 1 && stageNumber <= TotalStages)
        {
            CurrentStage = stageNumber;
            SceneFlow.Load(GetStageSceneName(stageNumber));
        }
    }

    /// <summary>
    /// 進行状況をリセット
    /// </summary>
    public static void ResetProgress()
    {
        CurrentStage = 1;
        CurrentStageId = "stage_001";
        CurrentStageData = null;
        MaxClearedStage = 0;
        PlayerPrefs.Save();
    }
}
