using UnityEngine;

/// <summary>
/// プレイヤーの見た目（スキン）。取った星の数で増える。Resources/PlayerSkins.asset を1つ置く。
/// 当たり判定は変えない。形と色だけを変える
/// </summary>
[CreateAssetMenu(menuName = "Mouhitotsu/Player Skins", fileName = "PlayerSkins")]
public class PlayerSkins : ScriptableObject
{
    [System.Serializable]
    public class Skin
    {
        [Tooltip("白い体に目を描いた絵。色は下の color を掛ける")]
        public Sprite sprite;
        public Color color = Color.white;
        [Tooltip("使えるようになる星の数（星を全部取ってクリアした面の数）")]
        public int stars;
        [Tooltip("色を虹のように回す")]
        public bool rainbow;
    }

    public Skin[] skins;

    [Tooltip("虹の色が1周する秒数")]
    public float rainbowCycle = 4f;
    [Range(0f, 1f)] public float rainbowSaturation = 0.5f;

    private const string SelectedKey = "Skin";

    private static PlayerSkins instance;

    public static PlayerSkins Instance
    {
        get
        {
            if (instance == null) instance = Resources.Load<PlayerSkins>("PlayerSkins");
            return instance;
        }
    }

    public int Count => skins != null ? skins.Length : 0;

    /// <summary>星を全部取ってクリアした面の数。扉の無い候補の面と、後から星を外した面は数えない（総数の PlayerStats.StarStages と同じ数え方）</summary>
    public static int CollectedStars()
    {
        if (StageDatabase.Instance == null) return 0;
        int n = 0;
        foreach (StageData stage in StageDatabase.Instance.GetBuiltInStages())
        {
            if (StageManager.IsStarCollected(stage) && StageManager.HasStar(stage) && StageDatabase.Instance.IsMainStage(stage)) n++;
        }
        return n;
    }

    public bool IsUnlocked(int index, int collected)
    {
        return index >= 0 && index < Count && collected >= skins[index].stars;
    }

    /// <summary>選んであるスキン。使えないもの（記録を消したときなど）は最初のスキンにする</summary>
    public int Selected
    {
        get
        {
            int i = PlayerPrefs.GetInt(SelectedKey, 0);
            return IsUnlocked(i, CollectedStars()) ? i : 0;
        }
        set
        {
            PlayerPrefs.SetInt(SelectedKey, value);
            PlayerPrefs.Save();
        }
    }

    public Skin Get(int index) => index >= 0 && index < Count ? skins[index] : null;

    /// <summary>そのスキンの今の色。虹のスキンは時間で回る</summary>
    public Color ColorOf(Skin skin, float time)
    {
        if (skin == null) return VisualTheme.Instance.player;
        if (!skin.rainbow) return skin.color;
        float hue = Mathf.Repeat(time / Mathf.Max(0.1f, rainbowCycle), 1f);
        return Color.HSVToRGB(hue, rainbowSaturation, 1f);
    }

    /// <summary>選んであるスキンの今の色。スキンが無いときはテーマのプレイヤーの色</summary>
    public static Color CurrentColor()
    {
        PlayerSkins s = Instance;
        if (s == null || s.Count == 0) return VisualTheme.Instance.player;
        return s.ColorOf(s.Get(s.Selected), Time.unscaledTime);
    }
}
