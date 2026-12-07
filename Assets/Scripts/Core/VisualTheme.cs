using UnityEngine;

/// <summary>
/// 見た目の色をまとめたデータ。Resources/VisualTheme.asset を1つ置いて全体で共有する。
/// 役割ごとに色を決める（背景は暗く、プレイヤーがいちばん明るい）。
/// </summary>
[CreateAssetMenu(menuName = "Mouhitotsu/Visual Theme", fileName = "VisualTheme")]
public class VisualTheme : ScriptableObject
{
    [Header("世界")]
    [Tooltip("ワールドの決まらない面（タイトルや作りかけの面）の色。ワールドごとの色は下の worlds")]
    public Color background = new Color32(0x12, 0x16, 0x2B, 0xFF);
    public Color wall = new Color32(0x2B, 0x33, 0x58, 0xFF);
    [Tooltip("部屋の中のマス目に掛ける色。マス目の線はこの色、地はこの色の7割の明るさになる")]
    public Color floor = new Color32(0x1F, 0x27, 0x4A, 0xFF);

    [Tooltip("ワールドごとの背景・部屋の中・壁の色。1番めがワールド1。足りないワールドは上の色を使う")]
    public WorldColors[] worlds =
    {
        new WorldColors(new Color32(0x12, 0x16, 0x2B, 0xFF), new Color32(0x1F, 0x27, 0x4A, 0xFF), new Color32(0x2B, 0x33, 0x58, 0xFF)), // 1 紺
        new WorldColors(new Color32(0x0A, 0x1A, 0x1F, 0xFF), new Color32(0x14, 0x30, 0x38, 0xFF), new Color32(0x1B, 0x40, 0x4A, 0xFF)), // 2 深い青緑
        new WorldColors(new Color32(0x1A, 0x10, 0x1E, 0xFF), new Color32(0x33, 0x1D, 0x3A, 0xFF), new Color32(0x4C, 0x2A, 0x52, 0xFF)), // 3 ぶどう色
        new WorldColors(new Color32(0x1C, 0x17, 0x0F, 0xFF), new Color32(0x36, 0x2C, 0x1C, 0xFF), new Color32(0x52, 0x43, 0x2A, 0xFF)), // 4 黄土
        new WorldColors(new Color32(0x07, 0x06, 0x0E, 0xFF), new Color32(0x16, 0x12, 0x2A, 0xFF), new Color32(0x30, 0x27, 0x55, 0xFF)), // 5 宇宙
    };
    [Tooltip("マップ部屋の関所（=）。ワールドの面を半分クリアすると消える壁")]
    public Color gate = new Color32(0x7A, 0x5C, 0xC8, 0xFF);
    [Tooltip("今の重力で立てる面のふち")]
    public Color standableEdge = new Color32(0xF2, 0xF5, 0xFF, 0xFF);

    [Header("もの")]
    public Color player = new Color32(0xFF, 0xD1, 0x66, 0xFF);
    public Color goal = new Color32(0x6E, 0xF0, 0xC2, 0xFF);
    public Color hazard = new Color32(0xFF, 0x5A, 0x6E, 0xFF);
    public Color switchOn = new Color32(0x5A, 0xC8, 0xFA, 0xFF);
    public Color switchOff = new Color32(0x5A, 0x63, 0x88, 0xFF);

    [Header("予告線")]
    public Color trajectory = new Color32(0xFF, 0xD1, 0x66, 0xC0);
    [Tooltip("跳ぶとトゲや落下に当たるときの予告線。線はそこで切れる")]
    public Color trajectoryDanger = new Color32(0xFF, 0x3B, 0x52, 0xB0);

    [System.Serializable]
    public class WorldColors
    {
        public Color background;
        [Tooltip("部屋の中のマス目に掛ける色")]
        public Color floor;
        public Color wall;

        public WorldColors(Color background, Color floor, Color wall)
        {
            this.background = background;
            this.floor = floor;
            this.wall = wall;
        }
    }

    private static VisualTheme instance;
    private static int currentWorld;

    /// <summary>これから読む面のワールド。0 はワールドの決まらない面</summary>
    public static void UseWorld(int world) => currentWorld = world;

    private WorldColors Current =>
        worlds != null && currentWorld >= 1 && currentWorld <= worlds.Length ? worlds[currentWorld - 1] : null;

    /// <summary>いまのワールドの色。面を読むときに UseWorld で決まる</summary>
    public Color CurrentBackground => Current != null ? Current.background : background;
    public Color CurrentFloor => Current != null ? Current.floor : floor;
    public Color CurrentWall => Current != null ? Current.wall : wall;

    public static VisualTheme Instance
    {
        get
        {
            if (instance == null)
            {
                instance = Resources.Load<VisualTheme>("VisualTheme");
                if (instance == null) instance = CreateInstance<VisualTheme>();
            }
            return instance;
        }
    }
}
