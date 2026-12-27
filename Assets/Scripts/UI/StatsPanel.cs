using TMPro;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// タイトルの「★数」のボタンで開く、遊んだ記録の画面。記号と数字だけで出す。
/// 画面のどこかを押すと閉じる
/// </summary>
public class StatsPanel : MonoBehaviour
{
    [SerializeField] private Button openButton;
    [Tooltip("ボタンに出す、集めた星の数")]
    [SerializeField] private TMP_Text openLabel;
    [SerializeField] private GameObject panel;
    [Tooltip("開くときに閉じる、ほかのパネル")]
    [SerializeField] private GameObject[] closeOthers;

    [Header("数")]
    [SerializeField] private TMP_Text clears;
    [SerializeField] private TMP_Text stars;
    [SerializeField] private TMP_Text jumps;
    [SerializeField] private TMP_Text switches;
    [SerializeField] private TMP_Text deaths;
    [SerializeField] private TMP_Text time;

    private void Start()
    {
        if (panel != null)
        {
            panel.SetActive(false);
            Button close = panel.GetComponent<Button>();
            if (close != null) close.onClick.AddListener(Hide);
        }
        if (openButton != null) openButton.onClick.AddListener(Toggle);
        if (openLabel != null) openLabel.text = $"★{PlayerSkins.CollectedStars()}";
    }

    private void Update()
    {
        // Esc でも閉じる
        if (GameInput.PauseDown) Hide();
    }

    public void Toggle()
    {
        if (panel == null) return;
        bool show = !panel.activeSelf;
        if (show)
        {
            Refresh();
            if (closeOthers != null) foreach (GameObject other in closeOthers) if (other != null) other.SetActive(false);
        }
        panel.SetActive(show);
        AudioManager.Instance?.PlaySelect();
    }

    public void Hide()
    {
        if (panel != null) panel.SetActive(false);
    }

    private void Refresh()
    {
        PlayerStats.CountClears(out int cleared, out int total);
        Set(clears, $"{cleared}/{total}");
        Set(stars, $"{PlayerSkins.CollectedStars()}/{PlayerStats.StarStages()}");
        Set(jumps, PlayerStats.Get(PlayerStats.Kind.Jumps).ToString());
        Set(switches, PlayerStats.Get(PlayerStats.Kind.Switches).ToString());
        Set(deaths, PlayerStats.Get(PlayerStats.Kind.Deaths).ToString());
        Set(time, PlayerStats.FormatTime(PlayerStats.Get(PlayerStats.Kind.Seconds)));
    }

    private static void Set(TMP_Text text, string value)
    {
        if (text != null) text.text = value;
    }
}
