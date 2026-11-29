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

        if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.UpArrow)
            || Input.GetKeyDown(KeyCode.Q) || Input.GetKeyDown(KeyCode.E))
        {
            hintText.gameObject.SetActive(false);
        }
    }
}
