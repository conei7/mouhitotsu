using TMPro;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// タイトルの顔の左右の ◀ ▶ でスキンを選ぶ。まだ使えないスキンは暗く出し、星の数（今/要る数）を見せる。
/// 使えるスキンを出したときだけ選んだことにする
/// </summary>
public class SkinPicker : MonoBehaviour
{
    [SerializeField] private Image face;
    [SerializeField] private Button prevButton;
    [SerializeField] private Button nextButton;
    [Tooltip("まだ使えないスキンを出したときの星の数")]
    [SerializeField] private TMP_Text needText;
    [Tooltip("まだ使えないスキンの影の色")]
    [SerializeField] private Color lockedColor = new Color(1f, 1f, 1f, 0.18f);

    private PlayerSkins skins;
    private int shown;
    private int collected;

    private void Start()
    {
        skins = PlayerSkins.Instance;
        bool any = skins != null && skins.Count > 1;
        if (prevButton != null) prevButton.gameObject.SetActive(any);
        if (nextButton != null) nextButton.gameObject.SetActive(any);
        if (!any)
        {
            if (needText != null) needText.text = "";
            return;
        }

        collected = PlayerSkins.CollectedStars();
        shown = skins.Selected;
        if (prevButton != null) prevButton.onClick.AddListener(() => Step(-1));
        if (nextButton != null) nextButton.onClick.AddListener(() => Step(1));
        Show();
    }

    private void Step(int delta)
    {
        shown = (shown + delta + skins.Count) % skins.Count;
        if (skins.IsUnlocked(shown, collected)) skins.Selected = shown;
        AudioManager.Instance?.PlaySelect();
        Show();
        if (face != null) Effects.Pop(face.transform);
    }

    private void Show()
    {
        PlayerSkins.Skin skin = skins.Get(shown);
        bool unlocked = skins.IsUnlocked(shown, collected);
        if (face != null)
        {
            if (skin.sprite != null) face.sprite = skin.sprite;
            face.color = unlocked ? skins.ColorOf(skin, Time.unscaledTime) : lockedColor;
        }
        if (needText != null) needText.text = unlocked ? "" : $"★{collected}/{skin.stars}";
    }

    private void Update()
    {
        if (skins == null || face == null) return;
        PlayerSkins.Skin skin = skins.Get(shown);
        if (skin != null && skin.rainbow && skins.IsUnlocked(shown, collected))
        {
            face.color = skins.ColorOf(skin, Time.unscaledTime);
        }
    }
}
