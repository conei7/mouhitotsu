using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// 音量設定UI - スライダーで音量調整
/// </summary>
public class VolumeSettingsUI : MonoBehaviour
{
    [Header("Sliders")]
    [SerializeField] private Slider masterSlider;
    [SerializeField] private Slider bgmSlider;
    [SerializeField] private Slider sfxSlider;

    [Header("Labels (Optional)")]
    [SerializeField] private TMPro.TextMeshProUGUI masterLabel;
    [SerializeField] private TMPro.TextMeshProUGUI bgmLabel;
    [SerializeField] private TMPro.TextMeshProUGUI sfxLabel;

    private void Awake()
    {
        // 線が細いので、指で押せる幅を上下に広げる。見た目は変わらない
        foreach (Slider slider in new[] { masterSlider, bgmSlider, sfxSlider })
        {
            Transform line = slider != null ? slider.transform.Find("Background") : null;
            Image image = line != null ? line.GetComponent<Image>() : null;
            if (image != null) image.raycastPadding = new Vector4(-20f, -28f, -20f, -28f);
        }
    }

    private void Start()
    {
        // AudioManager の値でスライダーを初期化
        if (AudioManager.Instance != null)
        {
            if (masterSlider != null)
            {
                masterSlider.value = AudioManager.Instance.MasterVolume;
                masterSlider.onValueChanged.AddListener(OnMasterVolumeChanged);
            }
            if (bgmSlider != null)
            {
                bgmSlider.value = AudioManager.Instance.BGMVolume;
                bgmSlider.onValueChanged.AddListener(OnBGMVolumeChanged);
            }
            if (sfxSlider != null)
            {
                sfxSlider.value = AudioManager.Instance.SFXVolume;
                sfxSlider.onValueChanged.AddListener(OnSFXVolumeChanged);
            }
        }

        UpdateLabels();
    }

    private void OnMasterVolumeChanged(float value)
    {
        AudioManager.Instance?.SetMasterVolume(value);
        UpdateLabels();
    }

    private void OnBGMVolumeChanged(float value)
    {
        AudioManager.Instance?.SetBGMVolume(value);
        UpdateLabels();
    }

    private void OnSFXVolumeChanged(float value)
    {
        AudioManager.Instance?.SetSFXVolume(value);
        UpdateLabels();
    }

    private void UpdateLabels()
    {
        if (masterLabel != null && masterSlider != null)
        {
            masterLabel.text = $"Master {Mathf.RoundToInt(masterSlider.value * 100)}%";
        }
        if (bgmLabel != null && bgmSlider != null)
        {
            bgmLabel.text = $"Music {Mathf.RoundToInt(bgmSlider.value * 100)}%";
        }
        if (sfxLabel != null && sfxSlider != null)
        {
            sfxLabel.text = $"Sound {Mathf.RoundToInt(sfxSlider.value * 100)}%";
        }
    }

    private void OnDestroy()
    {
        // リスナー解除
        if (masterSlider != null) masterSlider.onValueChanged.RemoveListener(OnMasterVolumeChanged);
        if (bgmSlider != null) bgmSlider.onValueChanged.RemoveListener(OnBGMVolumeChanged);
        if (sfxSlider != null) sfxSlider.onValueChanged.RemoveListener(OnSFXVolumeChanged);
    }
}
