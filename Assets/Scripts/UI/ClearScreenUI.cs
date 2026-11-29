using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.SceneManagement;
using TMPro;

/// <summary>
/// クリア画面UI - 次のステージへ進むか、タイトルに戻るか選択
/// </summary>
public class ClearScreenUI : MonoBehaviour
{
    [Header("UI Elements")]
    [SerializeField] private TextMeshProUGUI stageText;
    [SerializeField] private TextMeshProUGUI messageText;
    [SerializeField] private GameObject nextStageButton;
    [Tooltip("次の面が無いときに選んでおくボタン")]
    [SerializeField] private GameObject hubButton;

    [Header("Scene Names")]
    [SerializeField] private string titleSceneName = "TitleScene";
    [SerializeField] private string editorSceneName = "EditorScene";

    private void Start()
    {
        UpdateUI();
    }

    private void UpdateUI()
    {
        bool hasNextStage = StageManager.HasNextStage();

        // ステージ番号表示
        if (stageText != null)
        {
            if (StageManager.CurrentStageData != null)
            {
                stageText.text = StageManager.CurrentStageData.name;
            }
            else
            {
                stageText.text = StageManager.CurrentStage.ToString();
            }
        }

        // メッセージ表示
        if (messageText != null)
        {
            messageText.text = hasNextStage ? "クリア" : "ぜんぶクリア";
        }

        // 次のステージボタンの表示/非表示
        if (nextStageButton != null)
        {
            nextStageButton.SetActive(hasNextStage);
        }

        // 次の面が無いときは「マップへ」を選んでおく。キーボードだけで進めるように
        if (!hasNextStage && hubButton != null && EventSystem.current != null)
        {
            EventSystem.current.SetSelectedGameObject(hubButton);
        }
    }

    private void Update()
    {
        if (Input.GetKeyDown(KeyCode.R))
        {
            OnRetryClick();
        }
    }

    /// <summary>
    /// 次のステージへ進むボタン
    /// </summary>
    public void OnNextStageClick()
    {
        AudioManager.Instance?.PlaySelect();
        StageManager.GoToNextStage();
    }

    /// <summary>
    /// 現在のステージをリトライ
    /// </summary>
    public void OnRetryClick()
    {
        AudioManager.Instance?.PlaySelect();
        StageManager.RetryCurrentStage();
    }

    /// <summary>
    /// マップ部屋へ戻るボタン
    /// </summary>
    public void OnHubClick()
    {
        AudioManager.Instance?.PlaySelect();
        StageManager.GoToHub();
    }

    /// <summary>
    /// タイトルへ戻るボタン
    /// </summary>
    public void OnTitleClick()
    {
        AudioManager.Instance?.PlaySelect();
        SceneFlow.Load(titleSceneName);
    }
}

