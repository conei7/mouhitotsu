using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// 設定パネルの表示/非表示を切り替える
/// </summary>
public class SettingsToggle : MonoBehaviour
{
    [Header("Settings Panel")]
    [SerializeField] private GameObject settingsPanel;
    [Tooltip("開くときに閉じる、ほかのパネル")]
    [SerializeField] private GameObject[] closeOthers;

    private void Start()
    {
        // 開始時は非表示
        if (settingsPanel != null)
        {
            settingsPanel.SetActive(false);
        }
    }

    private void Update()
    {
        // Esc でも閉じる
        if (GameInput.PauseDown) HideSettings();
    }

    public void ToggleSettings()
    {
        if (settingsPanel != null)
        {
            bool show = !settingsPanel.activeSelf;
            if (show && closeOthers != null)
            {
                foreach (GameObject other in closeOthers) if (other != null) other.SetActive(false);
            }
            settingsPanel.SetActive(show);
        }
    }

    public void ShowSettings()
    {
        if (settingsPanel != null)
        {
            settingsPanel.SetActive(true);
        }
    }

    public void HideSettings()
    {
        if (settingsPanel != null)
        {
            settingsPanel.SetActive(false);
        }
    }
}
