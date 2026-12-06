using UnityEngine;

/// <summary>
/// 見た目の色をまとめたデータ。Resources/VisualTheme.asset を1つ置いて全体で共有する。
/// 役割ごとに色を決める（背景は暗く、プレイヤーがいちばん明るい）。
/// </summary>
[CreateAssetMenu(menuName = "Mouhitotsu/Visual Theme", fileName = "VisualTheme")]
public class VisualTheme : ScriptableObject
{
    [Header("世界")]
    public Color background = new Color32(0x12, 0x16, 0x2B, 0xFF);
    public Color wall = new Color32(0x2B, 0x33, 0x58, 0xFF);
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

    private static VisualTheme instance;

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
