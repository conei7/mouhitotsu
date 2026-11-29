using UnityEngine;

/// <summary>
/// タイトル画面 - Startボタンにアタッチしてください
/// </summary>
public class TitleButton : MonoBehaviour
{
    [SerializeField] private string editorSceneName = "EditorScene";

    public void OnStartClick()
    {
        AudioManager.Instance?.PlaySelect();
        // 一度でもクリアしていればマップ部屋へ。初めてなら最初の面をすぐ遊ばせる
        if (StageManager.MaxClearedStage > 0)
        {
            StageManager.GoToHub();
            return;
        }

        if (GameManager.Instance != null)
        {
            GameManager.Instance.StartGame();
        }
        else
        {
            // GameManagerがない場合はStageManagerを直接使用
            StageManager.CurrentStage = 1;
            StageManager.GoToStage(1);
        }
    }

    /// <summary>
    /// 続きから開始（最後にクリアしたステージの次から）
    /// </summary>
    public void OnContinueClick()
    {
        AudioManager.Instance?.PlaySelect();
        int nextStage = StageManager.MaxClearedStage + 1;
        if (nextStage > StageManager.TotalStages)
        {
            nextStage = StageManager.TotalStages;
        }
        StageManager.GoToStage(nextStage);
    }

    /// <summary>
    /// ステージセレクト画面へ
    /// </summary>
    public void OnStageSelectClick()
    {
        AudioManager.Instance?.PlaySelect();
        SceneFlow.Load("StageSelectScene");
    }

    /// <summary>
    /// マップエディタへ
    /// </summary>
    public void OnMapEditorClick()
    {
        AudioManager.Instance?.PlaySelect();
        SceneFlow.Load(editorSceneName);
    }
}
