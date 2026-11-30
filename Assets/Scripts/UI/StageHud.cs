using System.Collections;
using TMPro;
using UnityEngine;

/// <summary>
/// プレイ中の表示。面に入ったときにステージ名を大きく出し、すぐ消す。やり直しでは出さない。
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
    [Tooltip("しばらく解けずにいるときだけ隅に出す「R やり直し」")]
    [SerializeField] private TextMeshProUGUI retryHintText;
    [Tooltip("面に入ってから、やり直しの表示を出すまでの秒数")]
    [SerializeField] private float retryHintDelay = 15f;
    [SerializeField] private float retryHintAlpha = 0.55f;

    private StageData stage;

    private void Start()
    {
        stage = StageManager.CurrentStageData;
        string stageName = stage != null ? stage.name : "";

        if (stageNameText != null) stageNameText.text = stageName;

        if (hintText != null)
        {
            bool hasHint = stage != null && !string.IsNullOrEmpty(stage.hint);
            hintText.gameObject.SetActive(hasHint);
            if (hasHint) hintText.text = stage.hint;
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

        float target = Time.timeSinceLevelLoad >= retryHintDelay ? retryHintAlpha : 0f;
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

        if (hintText == null || !hintText.gameObject.activeSelf) return;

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
            if (Input.GetKeyDown(KeyCode.Tab) || Input.GetKeyDown(KeyCode.M)) hintText.gameObject.SetActive(false);
            return;
        }

        if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.UpArrow)
            || Input.GetKeyDown(KeyCode.Q) || Input.GetKeyDown(KeyCode.E))
        {
            hintText.gameObject.SetActive(false);
        }
    }
}
