using TMPro;
using UnityEngine;

/// <summary>
/// プレイ中の表示。ステージ名と、そのステージの1行ヒントを出す。
/// ヒントはプレイヤーがジャンプしたら消す。
/// </summary>
public class StageHud : MonoBehaviour
{
    [SerializeField] private TextMeshProUGUI stageNameText;
    [SerializeField] private TextMeshProUGUI hintText;

    private void Start()
    {
        StageData stage = StageManager.CurrentStageData;

        if (stageNameText != null)
        {
            stageNameText.text = stage != null ? stage.name : "";
        }

        if (hintText != null)
        {
            bool hasHint = stage != null && !string.IsNullOrEmpty(stage.hint);
            hintText.gameObject.SetActive(hasHint);
            if (hasHint) hintText.text = stage.hint;
        }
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
