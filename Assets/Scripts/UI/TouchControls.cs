using UnityEngine;

/// <summary>
/// 画面上のボタンをまとめて出し入れする。スマホやタブレットのときと、一度でも画面に触れたときに出す
/// </summary>
public class TouchControls : MonoBehaviour
{
    [SerializeField] private GameObject panel;
    [Tooltip("マップ部屋でだけ出すボタン（扉に入る）")]
    [SerializeField] private GameObject hubOnly;

    [Tooltip("扉の前にいないときの、扉のボタンの濃さ")]
    [SerializeField, Range(0f, 1f)] private float doorIdleAlpha = 0.35f;

    private CanvasGroup doorGroup;
    private TouchButton doorButton;

    private void Awake()
    {
        if (hubOnly == null) return;
        doorButton = hubOnly.GetComponentInChildren<TouchButton>(true);
        doorGroup = hubOnly.GetComponent<CanvasGroup>();
        if (doorGroup == null) doorGroup = hubOnly.AddComponent<CanvasGroup>();
    }

    private void OnEnable()
    {
        GameInput.ReleaseAll();
        Apply();
    }

    private void Update()
    {
        if (!GameInput.Touched && Input.touchCount > 0) GameInput.Touched = true;
        Apply();
    }

    private void Apply()
    {
        bool show = GameInput.TouchMode;
        if (panel != null && panel.activeSelf != show) panel.SetActive(show);
        bool hub = StageManager.IsInHub;
        if (hubOnly != null && hubOnly.activeSelf != hub) hubOnly.SetActive(hub);

        // 入れる扉の前に立ったときだけ明るくする。どのボタンで入るかが、立った瞬間に分かる
        bool ready = hub && StageDoor.CanEnterNow;
        if (doorGroup != null) doorGroup.alpha = ready ? 1f : doorIdleAlpha;
        if (doorButton != null) doorButton.Lit = ready;
    }
}
