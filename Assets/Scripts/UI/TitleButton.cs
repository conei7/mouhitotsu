using UnityEngine;
#if UNITY_WEBGL && !UNITY_EDITOR
using System.Runtime.InteropServices;
#endif

/// <summary>
/// タイトル画面 - Startボタンにアタッチしてください
/// </summary>
public class TitleButton : MonoBehaviour
{
    /// <summary>ブラウザのマップエディタ。どこからでも開ける公開の URL。</summary>
    public const string MapEditorUrl = "https://mouhitotsu.conei7-finance.workers.dev/editor/";

#if UNITY_WEBGL && !UNITY_EDITOR
    [DllImport("__Internal")] private static extern void GppOpenMapEditor();
#endif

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
    /// マップエディタへ。ブラウザのマップエディタを開く（保存が家のサーバーに入る）。
    /// 以前のゲーム内のエディタ（EditorScene）はプロジェクトに残してあるが、ビルドには入れない。
    /// </summary>
    public void OnMapEditorClick()
    {
        AudioManager.Instance?.PlaySelect();
#if UNITY_WEBGL && !UNITY_EDITOR
        GppOpenMapEditor();
#else
        Application.OpenURL(MapEditorUrl);
#endif
    }
}
