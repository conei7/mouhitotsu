using System.Collections;
using TMPro;
using UnityEngine;

/// <summary>
/// プレイ中の表示。面に入ったときに面の番号を大きく出し、すぐ消す。やり直しでは出さない。
/// そのステージの1行ヒントは、プレイヤーがジャンプしたら消す。
/// </summary>
public class StageHud : MonoBehaviour
{
    [SerializeField] private TextMeshProUGUI stageNameText;
    [SerializeField] private TextMeshProUGUI hintText;
    [Tooltip("始まるときに中央へ大きく出すステージ名")]
    [SerializeField] private TextMeshProUGUI introText;
    [SerializeField] private CanvasGroup introGroup;
    [SerializeField] private float introHold = 0.55f;
    [SerializeField] private float introFade = 0.35f;
    [Tooltip("しばらく解けずにいるときだけ隅に出す、R のキーとやり直しの絵")]
    [SerializeField] private TextMeshProUGUI retryHintText;
    [Tooltip("面に入ってから、やり直しの表示を出すまでの秒数")]
    [SerializeField] private float retryHintDelay = 15f;
    [SerializeField] private float retryHintAlpha = 0.55f;

    private StageData stage;
    private CharacterBase player;
    private Vector2 hintAnchor;
    private float hintStill;

    [Tooltip("ヒントが消えた後、同じ場所にこの秒数とどまったらもう一度出す")]
    [SerializeField] private float hintAgainDelay = 5f;
    [Tooltip("この距離（マス）より遠くへ進んだら、とどまっていないと見なす")]
    [SerializeField] private float hintAgainRange = 3f;

    public static StageHud Instance { get; private set; }

    private void Awake()
    {
        Instance = this;
    }

    /// <summary>
    /// 消えたヒントを、同じ場所にとどまっていたらもう一度出す。操作を忘れて止まっている人に見せる
    /// </summary>
    private void UpdateHintAgain()
    {
        if (hintText == null || hintText.gameObject.activeSelf) return;
        if (stage == null || string.IsNullOrEmpty(stage.hint) || Time.timeScale == 0f) return;
        if (player == null) player = FindObjectOfType<CharacterBase>();
        if (player == null || player.IsInGoal) return;

        Vector2 now = player.transform.position;
        if (Vector2.Distance(now, hintAnchor) > hintAgainRange)
        {
            hintAnchor = now;
            hintStill = 0f;
            return;
        }

        hintStill += Time.deltaTime;
        if (hintStill >= hintAgainDelay)
        {
            hintStill = 0f;
            hintText.gameObject.SetActive(true);
        }
    }

    private bool hintForTouch;
    private float hintHeight = -1f;
    [Tooltip("縦長の画面を指で操作しているとき、ヒントを画面の下からどれだけ上に出すか（Canvas の単位）。下のボタンに重ねない")]
    [SerializeField] private float hintHeightForTouch = 265f;

    /// <summary>縦長の画面では左右のボタンの間が狭いので、ヒントをボタンより上に出す</summary>
    private void PlaceHint()
    {
        RectTransform rect = hintText.rectTransform;
        Vector2 at = rect.anchoredPosition;
        if (hintHeight < 0f) hintHeight = at.y;
        float y = GameInput.TouchMode && Screen.height > Screen.width ? hintHeightForTouch : hintHeight;
        if (at.y != y) rect.anchoredPosition = new Vector2(at.x, y);
    }

    /// <summary>指で操作しているときは、キーでなくボタンの印で書く</summary>
    private void WriteHint()
    {
        PlaceHint();
        hintForTouch = GameInput.TouchMode;
        hintText.text = hintForTouch ? UiText.FormatTouch(stage.hint) : UiText.Format(stage.hint);
    }

    private void HideHint()
    {
        hintText.gameObject.SetActive(false);
        hintStill = 0f;
        if (player == null) player = FindObjectOfType<CharacterBase>();
        if (player != null) hintAnchor = player.transform.position;
    }

    private string baseStageName = "";

    /// <summary>
    /// 隅に面の番号を出す。星のある面では後ろに星の印を付け、取ったら金色にする（UiText.Star）
    /// </summary>
    private void ShowStageName()
    {
        if (stageNameText == null) return;
        bool hasStar = StarPickup.Total > 0;
        stageNameText.text = baseStageName + (hasStar ? UiText.Star(StarPickup.AllCollected) : "");
    }

    private void OnDestroy()
    {
        StarPickup.Changed -= ShowStageName;
    }

    private void Start()
    {
        stage = StageManager.CurrentStageData;
        // 面の名前は出さず、番号だけを出す（「1-3」。マップ部屋は「World 1」）
        string stageName = stage == null ? "" : StageDatabase.Instance != null ? StageDatabase.Instance.GetStageCode(stage) : stage.name;

        baseStageName = stageName;
        ShowStageName();
        StarPickup.Changed += ShowStageName;

        if (hintText != null)
        {
            bool hasHint = stage != null && !string.IsNullOrEmpty(stage.hint);
            hintText.gameObject.SetActive(hasHint);
            if (hasHint) WriteHint();
        }

        if (retryHintText != null)
        {
            Color c = retryHintText.color;
            c.a = 0f;
            retryHintText.color = c;
        }

        if (introGroup != null)
        {
            // やり直すたびに出すとテンポが落ちる。ゴールが名前に隠れるのも毎回になる
            if (SceneFlow.LastLoadWasFast)
            {
                introGroup.alpha = 0f;
            }
            else
            {
                if (introText != null) introText.text = stageName;
                StartCoroutine(PlayIntro());
            }
        }
    }

    /// <summary>
    /// 詰んだときに R を思い出せるよう、時間がたってから隅に小さく出す。
    /// 初めから出すと、画面下のヒントと合わせて2行になってしまう
    /// </summary>
    private void UpdateRetryHint()
    {
        if (retryHintText == null) return;

        // 指で操作しているときは、やり直しのボタンがいつも出ている
        float target = Time.timeSinceLevelLoad >= retryHintDelay && !GameInput.TouchMode ? retryHintAlpha : 0f;
        Color color = retryHintText.color;
        if (Mathf.Approximately(color.a, target)) return;

        color.a = Mathf.MoveTowards(color.a, target, Time.unscaledDeltaTime * 2f);
        retryHintText.color = color;
    }

    private IEnumerator PlayIntro()
    {
        introGroup.alpha = 1f;
        yield return new WaitForSeconds(introHold);

        float t = 0f;
        while (t < introFade)
        {
            t += Time.deltaTime;
            introGroup.alpha = 1f - Mathf.Clamp01(t / introFade);
            yield return null;
        }
        introGroup.alpha = 0f;
    }

    private void Update()
    {
        UpdateRetryHint();
        UpdateHintAgain();

        if (hintText == null || !hintText.gameObject.activeSelf) return;
        if (stage != null && hintForTouch != GameInput.TouchMode) WriteHint();
        PlaceHint();

        // ポーズ中は隠す。ポーズ画面の下の操作説明と同じ場所に出ているため
        bool paused = Time.timeScale == 0f;
        if (hintText.enabled == paused) hintText.enabled = !paused;
        if (paused) return;

        // スイッチを踏んでからの操作を教えるヒントは、踏むまで残す
        if (stage != null && stage.hintAfterSwitch
            && (GravityController.Instance == null || !GravityController.Instance.HasSecondaryGravity))
        {
            return;
        }

        // 全体を見るキーを教えるヒントは、そのキーを押すまで残す
        if (stage != null && stage.hintUntilOverview)
        {
            if (GameInput.OverviewDown) HideHint();
            return;
        }

        if (GameInput.JumpDown || GameInput.SlowDown || Input.GetKeyDown(KeyCode.Q) || Input.GetKeyDown(KeyCode.E))
        {
            HideHint();
        }
    }
}
