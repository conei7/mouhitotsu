using UnityEngine;

/// <summary>
/// 画面上のボタンをまとめて出し入れする。スマホやタブレットのときと、一度でも画面に触れたときに出す
/// </summary>
public class TouchControls : MonoBehaviour
{
    [SerializeField] private GameObject panel;
    [Tooltip("マップ部屋でだけ出すボタン（扉に入る）")]
    [SerializeField] private GameObject hubOnly;

    private static bool touched;

    private void OnEnable()
    {
        GameInput.ReleaseAll();
        Apply();
    }

    private void Update()
    {
        if (!touched && Input.touchCount > 0) touched = true;
        Apply();
    }

    private void Apply()
    {
        bool show = GameInput.TouchWanted || touched || (Input.touchSupported && Application.isMobilePlatform);
        if (panel != null && panel.activeSelf != show) panel.SetActive(show);
        bool hub = StageManager.IsInHub;
        if (hubOnly != null && hubOnly.activeSelf != hub) hubOnly.SetActive(hub);
    }
}
