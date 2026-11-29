using UnityEngine;

/// <summary>
/// チャンネル別の色を管理するユーティリティクラス
/// ボタンと切り替え壁で同じ色を使用して対応関係を視覚化
/// </summary>
public static class ChannelColors
{
    // 10チャンネル分の色。画面全体の配色（VisualTheme）に合わせて、彩度を落としてある。
    // プレイヤーの黄・ゴールの緑・トゲの赤・重力スイッチの水色とは、見分けが付く色にする。
    private static readonly Color[] colors = new Color[]
    {
        new Color32(0xFF, 0x9F, 0x5A, 0xFF),   // 0: オレンジ
        new Color32(0xB4, 0x8C, 0xFF, 0xFF),   // 1: すみれ
        new Color32(0xB6, 0xE3, 0x6A, 0xFF),   // 2: 黄緑
        new Color32(0xFF, 0x8A, 0xD1, 0xFF),   // 3: ピンク
        new Color32(0x7C, 0x8C, 0xFF, 0xFF),   // 4: 藍
        new Color32(0xFF, 0xC2, 0xA8, 0xFF),   // 5: 桃
        new Color32(0xE0, 0x7A, 0xF0, 0xFF),   // 6: 赤紫
        new Color32(0x9F, 0xB4, 0xD9, 0xFF),   // 7: 灰青
        new Color32(0xD9, 0xC7, 0xA3, 0xFF),   // 8: 砂
        new Color32(0xC9, 0xB8, 0xFF, 0xFF),   // 9: 藤
    };

    /// <summary>
    /// チャンネルIDから色を取得
    /// </summary>
    public static Color GetColor(int channelId)
    {
        if (channelId < 0 || channelId >= colors.Length)
        {
            return Color.white;
        }
        return colors[channelId];
    }

    /// <summary>
    /// 無効状態の色を取得（半透明）
    /// </summary>
    public static Color GetDisabledColor(int channelId)
    {
        // 開いている壁は、うっすら跡が見える程度にする。
        // 色の計算がリニアなので、数字の割に濃く見える（0.18 だと半分近く塗ったように見えた）
        Color c = GetColor(channelId);
        c.a = 0.06f;
        return c;
    }

    /// <summary>
    /// 押された状態の色を取得（暗め）
    /// </summary>
    public static Color GetPressedColor(int channelId)
    {
        Color c = GetColor(channelId);
        return new Color(c.r * 0.6f, c.g * 0.6f, c.b * 0.6f, c.a);
    }

    /// <summary>
    /// チャンネル色の数を取得
    /// </summary>
    public static int ColorCount => colors.Length;

    /// <summary>
    /// チャンネル名を取得
    /// </summary>
    public static string GetChannelName(int channelId)
    {
        string[] names = { "オレンジ", "すみれ", "黄緑", "ピンク", "藍",
                          "桃", "赤紫", "灰青", "砂", "藤" };
        if (channelId < 0 || channelId >= names.Length)
        {
            return "不明";
        }
        return names[channelId];
    }
}
