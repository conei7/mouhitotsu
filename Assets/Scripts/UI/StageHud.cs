using System.Collections;
using TMPro;
using UnityEngine;

/// <summary>
/// プレイ中の表示。始まるときにステージ名を大きく出し、すぐ消す。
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

    private void Start()
    {
        StageData stage = StageManager.CurrentStageData;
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
            if (introText != null) introText.text = stageName;
            StartCoroutine(PlayIntro());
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

        if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.UpArrow)
            || Input.GetKeyDown(KeyCode.Q) || Input.GetKeyDown(KeyCode.E))
        {
            hintText.gameObject.SetActive(false);
        }
    }
}
