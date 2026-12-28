using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// ゲーム全体の状態を管理（シーン間で持続するシングルトン）
/// TitleSceneに配置するだけでOK
/// </summary>
public class GameManager : MonoBehaviour
{
    public static GameManager Instance { get; private set; }

    [Header("Stage Settings")]
    [SerializeField] private int totalStages = 5;

    [Header("Scene Names")]
    [SerializeField] private string clearSceneName = "ClearScene";
    [SerializeField] private string gameOverSceneName = "GameOverScene";
    [SerializeField] private string titleSceneName = "TitleScene";
    [SerializeField] private string editorSceneName = "EditorScene";

    [Header("Retry")]
    [Tooltip("やられてから同じステージをやり直すまでの時間（秒）")]
    [SerializeField] private float deathRetryDelay = 0.6f;

    private bool isGameOver = false;
    private CharacterBase currentPlayer;

    /// <summary>
    /// 現在のステージ番号
    /// </summary>
    public int CurrentStage => StageManager.CurrentStage;

    /// <summary>
    /// 次のステージがあるか
    /// </summary>
    public bool HasNextStage => StageManager.HasNextStage();

    private void Awake()
    {
        // シングルトン（シーン間で持続）
        if (Instance != null && Instance != this)
        {
            Destroy(gameObject);
            return;
        }
        Instance = this;
        DontDestroyOnLoad(gameObject);
        
        // 総ステージ数を設定
        StageManager.TotalStages = totalStages;
        
        // シーン読み込み時のイベント登録
        SceneManager.sceneLoaded += OnSceneLoaded;
    }

    private void OnDestroy()
    {
        SceneManager.sceneLoaded -= OnSceneLoaded;
    }

    private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
    {
        CancelPending();
        isGameOver = false;
        currentPlayer = null; // リセット
        
        // ステージシーンの場合、リトライ用に保存
        if (scene.name != clearSceneName && scene.name != gameOverSceneName && scene.name != titleSceneName && scene.name != editorSceneName
            && scene.name != StageManager.ENDING_SCENE)
        {
            StageManager.LastPlayedScene = scene.name;
        }
    }

    private void Update()
    {
        // Esc: タイトルではアプリ終了、それ以外はタイトルへ戻る（エディタのテストプレイ中は EditorManager が扱う）
        // 確認用。F2 で、マップ部屋の扉を全部開けるかどうかを切り替える。部屋にいるときは入り直して反映する
        if (DebugMode.Enabled && Input.GetKeyDown(KeyCode.F2))
        {
            StageManager.AllDoorsOpen = !StageManager.AllDoorsOpen;
            if (StageManager.IsInHub) StageManager.GoToHub();
        }

        // 試し中。F4 で、プレイヤーをコマの間もつないで描くかどうかを切り替える（CharacterBase.SmoothMotion）
        if (DebugMode.Enabled && Input.GetKeyDown(KeyCode.F4)) CharacterBase.SmoothMotion = !CharacterBase.SmoothMotion;

        if (Input.GetKeyDown(KeyCode.Escape) && !StageManager.IsEditorTestPlay && PauseMenu.Instance == null)
        {
            string active = SceneManager.GetActiveScene().name;
            if (active == titleSceneName)
            {
                // ブラウザで終わらせると画面が固まり、ページを開き直すまで動かない（2026-12-28）
                if (Application.platform != RuntimePlatform.WebGLPlayer) Application.Quit();
            }
            else if (active != editorSceneName)
            {
                GoToTitle();
            }
            return;
        }

        if (isGameOver) return;

        // プレイヤーを探す（RuntimeMapLoaderが生成するまで待つ）
        if (currentPlayer == null)
        {
            currentPlayer = FindObjectOfType<CharacterBase>();
            if (currentPlayer == null) return;
        }

        // リトライ（いつでも可能）
        if (GameInput.RetryDown && Time.timeScale > 0f)
        {
            Retry();
            return;
        }

        // ゴール判定
        if (currentPlayer.IsInGoal)
        {
            GameClear();
        }
    }

    public void OnCharacterDied()
    {
        if (isGameOver) return;
        isGameOver = true;
        pending = StartCoroutine(RetryAfterDeath());
    }

    /// <summary>
    /// やられたら同じステージをすぐやり直す。画面を挟まず、試行のテンポを保つ
    /// </summary>
    private IEnumerator RetryAfterDeath()
    {
        yield return new WaitForSeconds(deathRetryDelay);
        // isGameOver は読み込み直した後の OnSceneLoaded で戻す。ここで戻すと、暗転中に R やゴールがもう一度効いてしまう
        StageManager.RetryCurrentStage();
    }

    public void GameClear()
    {
        if (isGameOver) return;
        isGameOver = true;

        StageManager.ClearCurrentStage();
        PageEvents.Cleared(StageManager.CurrentStageData, StarPickup.AllCollected);
        // ゴールの瞬間に文字や印は出さない。ゴールへ寄ってはねる動きと粒の輪で見せる（2026-12-03 に★を外した）
        pending = StartCoroutine(ClearAfterCelebration());
    }

    /// <summary>やられた後とゴールの後に、少し待ってから場面を変えるもの</summary>
    private Coroutine pending;

    /// <summary>
    /// 待っている切り替えをやめる。待つ間にメニューからタイトルや部屋へ移ると、着いた後で引き戻されていた（2026-12-28）
    /// </summary>
    private void CancelPending()
    {
        if (pending != null) StopCoroutine(pending);
        pending = null;
    }

    /// <summary>
    /// ゴールの演出を見せてから次へ進む。マップ部屋のあるワールドの面は、クリア画面を挟まずに部屋へ戻る。
    /// 部屋では、いまクリアした面の扉の前に立つ
    /// </summary>
    private IEnumerator ClearAfterCelebration()
    {
        yield return new WaitForSeconds(GameTuning.Instance.goalCelebrateTime);
        // isGameOver はここで戻さない。暗転中もプレイヤーはゴールに重なっていて、2回めのクリアになり、もう一度読み込み直してしまう。
        // 読み込み直した後の OnSceneLoaded で戻る
        if (StageManager.IsWebTestPlay) StageManager.RetryCurrentStage();
        else if (StageManager.IsEditorTestPlay) SceneFlow.Load(editorSceneName);
        else if (StageManager.FromList) StageManager.GoBack();
        // 本体の最後の面をクリアしたら、終わりの場面を通ってから部屋へ戻る（2026-12-23）
        else if (StageManager.IsFinalStage(StageManager.CurrentStageData)) SceneFlow.Load(StageManager.ENDING_SCENE);
        else if (StageManager.ReturnsToHubOnClear) StageManager.GoToHub();
        else SceneFlow.Load(clearSceneName);
    }

    public void Retry()
    {
        isGameOver = false;
        StageManager.RetryCurrentStage();
    }

    public void GoToNextStage()
    {
        isGameOver = false;
        StageManager.GoToNextStage();
    }

    public void GoToTitle()
    {
        isGameOver = false;
        StageManager.IsWebTestPlay = false;
        SceneFlow.Load(titleSceneName);
    }

    /// <summary>
    /// ステージを選択して開始
    /// </summary>
    public void StartStage(int stageNumber)
    {
        isGameOver = false;
        StageManager.GoToStage(stageNumber);
    }

    /// <summary>
    /// 面の一覧から入ったことにして面を始める。クリアすると一覧へ戻る。
    /// ブラウザの批評の表（tools/web/review）の「遊ぶ」が呼ぶ。場面の切り替えが終わるまで待ってから入る。
    /// 呼び方: SendMessage('GameManager', 'StartStageFromList', 55)
    /// </summary>
    public void StartStageFromList(int stageNumber)
    {
        StopCoroutine(nameof(StartFromListWhenFree));
        StartCoroutine(nameof(StartFromListWhenFree), stageNumber);
    }

    private IEnumerator StartFromListWhenFree(int stageNumber)
    {
        while (SceneFlow.IsBusy || StageDatabase.Instance == null) yield return null;
        StageData stage = StageDatabase.Instance.GetBuiltInStages().Find(s => s.stageNumber == stageNumber);
        if (stage == null) yield break;
        isGameOver = false;
        StageManager.IsWebTestPlay = false;
        StageSelectUI.Remember(stage.id);
        StageManager.GoToStageFromList(stage);
    }

    /// <summary>
    /// ブラウザのエディタから、マップを1面だけ受け取って遊ぶ。json は StageJson の形（map にマップの文字）。
    /// クリアすると同じ面を初めからやり直す。呼び方: SendMessage('GameManager', 'PlayMapJson', json)
    /// </summary>
    public void PlayMapJson(string json)
    {
        StageJson data = JsonUtility.FromJson<StageJson>(json);
        if (data == null || string.IsNullOrEmpty(data.map)) { Debug.LogWarning("PlayMapJson: map is empty"); return; }
        StageData stage = StageData.Create("webtest", string.IsNullOrEmpty(data.name) ? "Test" : data.name, data.map);
        stage.hint = data.hint;
        stage.hintAfterSwitch = data.hintAfterSwitch;
        stage.hintUntilOverview = data.hintUntilOverview;
        isGameOver = false;
        StageManager.IsWebTestPlay = true;
        StageManager.GoToStage(stage);
    }

    /// <summary>
    /// ブラウザから面の一覧をまるごと受け取り、組み込みの面と入れ替える。json は CatalogJson の形。
    /// 入れ替えた後はタイトルへ戻る。エディタの「全部遊ぶ」が呼ぶ。呼び方: SendMessage('GameManager', 'ApplyCatalogJson', json)
    /// </summary>
    public void ApplyCatalogJson(string json)
    {
        if (StageDatabase.Instance == null) return;
        if (!StageDatabase.Instance.ApplyCatalogJson(json)) return;
        isGameOver = false;
        StageManager.IsWebTestPlay = false;
        SceneFlow.Load(titleSceneName);
    }

    /// <summary>
    /// ページを開いたときに読んだ面の一覧と入れ替える。タイトルにいれば、数を出し直すために読み直す。
    /// 読み終える前に遊び始めていたら、そのまま続ける。タイトルへ戻すと途中で追い出される（2026-12-28）。
    /// 呼び方: SendMessage('GameManager', 'LoadCatalogJson', json)
    /// </summary>
    public void LoadCatalogJson(string json)
    {
        if (SceneManager.GetActiveScene().name == titleSceneName) ApplyCatalogJson(json);
        else if (StageDatabase.Instance != null) StageDatabase.Instance.ApplyCatalogJson(json);
    }

    /// <summary>音と時間を止める。ブラウザのエディタへ戻っている間に使う。1 で止める</summary>
    public void SetMuted(int on)
    {
        AudioListener.pause = on != 0;
    }

    /// <summary>画面上のボタンを出すかどうか。1 で出す。呼び方: SendMessage('GameManager', 'SetTouchControls', 1)</summary>
    public void SetTouchControls(int on)
    {
        GameInput.TouchWanted = on != 0;
    }

    /// <summary>確認用の働き（DebugMode）を使えるようにする。ページの ?debug=1 から呼ぶ</summary>
    public void SetDebugMode(int on)
    {
        DebugMode.Request(on != 0);
    }

    /// <summary>
    /// ステージ1から開始
    /// </summary>
    public void StartGame()
    {
        StageManager.CurrentStage = 1;
        StageManager.GoToStage(1);
    }
}
