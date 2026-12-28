using UnityEngine;
using UnityEngine.Audio;

/// <summary>
/// オーディオ管理システム - BGMとSEの再生、音量調整
/// シーン間で持続するシングルトン
/// </summary>
public class AudioManager : MonoBehaviour
{
    public static AudioManager Instance { get; private set; }

    [Header("Audio Sources")]
    [SerializeField] private AudioSource bgmSource;
    [SerializeField] private AudioSource sfxSource;

    [Header("Sound Effects")]
    [SerializeField] private AudioClip jumpSound;
    [SerializeField] private AudioClip landSound;
    [SerializeField] private AudioClip switchSound;
    [Tooltip("スイッチを切ったときの音。空なら入れたときと同じ音")]
    [SerializeField] private AudioClip switchOffSound;
    [SerializeField] private AudioClip doorSound;
    [SerializeField] private AudioClip selectSound;
    [SerializeField] private AudioClip goalSound;
    [SerializeField] private AudioClip deathSound;

    [Header("音ごとの倍率")]
    [Tooltip("音の大きさをそろえるための倍率。1 で素材のまま。測り方は tools/sfx/measure.py")]
    [SerializeField, Range(0f, 1f)] private float jumpVolume = 0.6f;
    [SerializeField, Range(0f, 1f)] private float doorVolume = 0.8f;

    [Header("BGM")]
    [SerializeField] private AudioClip mainBGM;

    // 音量設定 (0.0 - 1.0)
    private float masterVolume = 1f;
    private float bgmVolume = 0.7f;
    private float sfxVolume = 1f;
    private float saveVolumeAt = -1f;

    // PlayerPrefs keys
    private const string MASTER_VOLUME_KEY = "MasterVolume";
    private const string BGM_VOLUME_KEY = "BGMVolume";
    private const string SFX_VOLUME_KEY = "SFXVolume";

    public float MasterVolume => masterVolume;
    public float BGMVolume => bgmVolume;
    public float SFXVolume => sfxVolume;

    private void Awake()
    {
        // シングルトン
        if (Instance != null && Instance != this)
        {
            Destroy(gameObject);
            return;
        }
        Instance = this;
        DontDestroyOnLoad(gameObject);

        // AudioSource がなければ作成
        if (bgmSource == null)
        {
            bgmSource = gameObject.AddComponent<AudioSource>();
            bgmSource.loop = true;
            bgmSource.playOnAwake = false;
        }
        if (sfxSource == null)
        {
            sfxSource = gameObject.AddComponent<AudioSource>();
            sfxSource.loop = false;
            sfxSource.playOnAwake = false;
        }

        // 保存された音量を読み込み
        LoadVolumeSettings();
    }

    private void Start()
    {
        // BGM 再生
        if (mainBGM != null)
        {
            PlayBGM(mainBGM);
        }
    }

    #region Volume Control

    public void SetMasterVolume(float volume)
    {
        masterVolume = Mathf.Clamp01(volume);
        UpdateVolumes();
        SaveVolumeSettings();
    }

    public void SetBGMVolume(float volume)
    {
        bgmVolume = Mathf.Clamp01(volume);
        UpdateVolumes();
        SaveVolumeSettings();
    }

    public void SetSFXVolume(float volume)
    {
        sfxVolume = Mathf.Clamp01(volume);
        UpdateVolumes();
        SaveVolumeSettings();
    }

    private void UpdateVolumes()
    {
        if (bgmSource != null)
        {
            bgmSource.volume = masterVolume * bgmVolume;
        }
        if (sfxSource != null)
        {
            sfxSource.volume = masterVolume * sfxVolume;
        }
    }

    private void SaveVolumeSettings()
    {
        PlayerPrefs.SetFloat(MASTER_VOLUME_KEY, masterVolume);
        PlayerPrefs.SetFloat(BGM_VOLUME_KEY, bgmVolume);
        PlayerPrefs.SetFloat(SFX_VOLUME_KEY, sfxVolume);
        saveVolumeAt = Time.unscaledTime + 0.5f;
    }

    /// <summary>つまみを動かしている間は毎コマ呼ばれるので、止まってから1回だけ書く（ブラウザでは書くたびに保存場所の全体を写す）</summary>
    private void Update()
    {
        if (saveVolumeAt < 0f || Time.unscaledTime < saveVolumeAt) return;
        saveVolumeAt = -1f;
        PlayerPrefs.Save();
    }

    private void LoadVolumeSettings()
    {
        masterVolume = PlayerPrefs.GetFloat(MASTER_VOLUME_KEY, 1f);
        bgmVolume = PlayerPrefs.GetFloat(BGM_VOLUME_KEY, 0.7f);
        sfxVolume = PlayerPrefs.GetFloat(SFX_VOLUME_KEY, 1f);
        UpdateVolumes();
    }

    #endregion

    #region BGM

    public void PlayBGM(AudioClip clip)
    {
        if (bgmSource == null || clip == null) return;
        
        bgmSource.clip = clip;
        bgmSource.Play();
    }

    public void StopBGM()
    {
        if (bgmSource != null)
        {
            bgmSource.Stop();
        }
    }

    public void PauseBGM()
    {
        if (bgmSource != null)
        {
            bgmSource.Pause();
        }
    }

    public void ResumeBGM()
    {
        if (bgmSource != null)
        {
            bgmSource.UnPause();
        }
    }

    #endregion

    #region SFX

    public void PlaySFX(AudioClip clip, float volume = 1f)
    {
        if (sfxSource == null || clip == null) return;

        // 全体と効果音の音量は sfxSource.volume に入れてある。ここで掛けると二重になる
        sfxSource.PlayOneShot(clip, volume);
    }

    // 便利メソッド
    public void PlayJump()
    {
        PlaySFX(jumpSound, jumpVolume);
    }

    /// <summary>strength は着地の強さ（0〜1）。弱い着地ほど小さく鳴らす</summary>
    public void PlayLand(float strength = 1f)
    {
        PlaySFX(landSound, Mathf.Clamp01(strength));
    }

    public void PlaySwitch(bool turnedOn = true)
    {
        PlaySFX(turnedOn || switchOffSound == null ? switchSound : switchOffSound);
    }

    public void PlayDoor()
    {
        PlaySFX(doorSound != null ? doorSound : switchSound, doorVolume);
    }

    public void PlaySelect()
    {
        PlaySFX(selectSound);
    }

    public void PlayGoal()
    {
        PlaySFX(goalSound);
    }

    public void PlayDeath()
    {
        PlaySFX(deathSound);
    }

    #endregion
}
