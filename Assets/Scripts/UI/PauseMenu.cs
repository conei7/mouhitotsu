using UnityEngine;
using UnityEngine.EventSystems;

/// <summary>
/// プレイ中のメニュー。Esc で開いて、時間を止める。
/// </summary>
public class PauseMenu : MonoBehaviour
{
    public static PauseMenu Instance { get; private set; }

    [SerializeField] private GameObject panel;
    [Tooltip("開いたときに選ばれているボタン")]
    [SerializeField] private GameObject firstSelected;
    [Tooltip("マップ部屋にいるときは隠すボタン")]
    [SerializeField] private GameObject hubButton;

    private bool paused;

    public bool IsPaused => paused;

    private void Awake()
    {
        Instance = this;
        if (panel != null) panel.SetActive(false);
    }

    private void Start()
    {
        if (hubButton != null) hubButton.SetActive(!StageManager.IsInHub);
    }

    private void OnDestroy()
    {
        if (Instance == this) Instance = null;
        Time.timeScale = 1f;
    }

    private void Update()
    {
        if (GameInput.PauseDown)
        {
            SetPaused(!paused);
        }
    }

    private void SetPaused(bool value)
    {
        paused = value;
        if (panel != null) panel.SetActive(paused);
        Time.timeScale = paused ? 0f : 1f;
        if (!paused) GameInput.IgnoreThisFrame();

        if (paused && EventSystem.current != null)
        {
            EventSystem.current.SetSelectedGameObject(firstSelected);
        }
    }

    public void OnResumeClick()
    {
        AudioManager.Instance?.PlaySelect();
        SetPaused(false);
    }

    public void OnRetryClick()
    {
        AudioManager.Instance?.PlaySelect();
        SetPaused(false);
        StageManager.RetryCurrentStage();
    }

    public void OnHubClick()
    {
        AudioManager.Instance?.PlaySelect();
        SetPaused(false);
        StageManager.GoBack();
    }

    public void OnTitleClick()
    {
        AudioManager.Instance?.PlaySelect();
        SetPaused(false);
        SceneFlow.Load("TitleScene");
    }
}
