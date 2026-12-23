using System.Text.RegularExpressions;

/// <summary>
/// 画面の文字を、言葉でなく番号・記号・キーの絵で組むための書き方。
/// 決めた理由は docs/decisions/2026-12-02-画面に言葉を出さない.md。
///   [R]        キーの絵（文字の後ろに薄い四角を敷く）
///   {restart}  絵。Assets/TextMesh Pro/Resources/Sprite Assets/UiIcons.asset にある名前
///              restart（やり直し）・home（マップ部屋）・gear（設定）・pause・door・overview（全体を見る）
/// 面のヒントもこの書き方で書ける（エディタの「名前とテーマ」）。
/// </summary>
public static class UiText
{
    private static readonly Regex KeyPattern = new Regex(@"\[([^\[\]<>]{1,8})\]");
    private static readonly Regex IconPattern = new Regex(@"\{([a-z]+)\}");

    /// <summary>絵を1つ。文字の色で塗る</summary>
    public static string Icon(string name) => $"<sprite=\"UiIcons\" name=\"{name}\" tint=1>";

    /// <summary>キーの絵を1つ。四角は文字の外へはみ出して描かれるので、前後に同じだけ空ける</summary>
    public static string Key(string label) => $"<space=0.3em><mark=#A9B4FF33 padding=\"22,22,6,6\">{label}</mark><space=0.3em>";

    /// <summary>マップ部屋とワールドの扉に出す名前</summary>
    public static string World(int number) => $"World {number}";

    /// <summary>星の印。取った星は金色、まだの星は薄く出す。面の番号の後ろに付ける</summary>
    public static string Star(bool collected) => collected ? " <color=#FFD166>★</color>" : " <alpha=#40>★";

    /// <summary>面の番号の後ろに付ける星の印。星の無い面は空</summary>
    public static string StarMark(StageData stage) =>
        StageManager.HasStar(stage) ? Star(StageManager.IsStarCollected(stage)) : "";

    /// <summary>
    /// 指で操作するときのヒント。キーの代わりに、画面上のボタンに描いてある印を出す。
    /// 「[Space] ↑」は ↑、「[Shift] Slow」は Slow、「[Tab] {overview}」は全体を見る絵になる
    /// </summary>
    public static string FormatTouch(string text)
    {
        if (string.IsNullOrEmpty(text)) return text;
        string rest = KeyPattern.Replace(text, "").Trim();
        if (rest.Length == 0) return text.Contains("[Space]") ? Key("↑") : Format(text);
        return IconPattern.IsMatch(rest) ? Format(rest) : Key(rest);
    }

    /// <summary>[R] と {restart} の書き方を、画面に出す形へ直す</summary>
    public static string Format(string text)
    {
        if (string.IsNullOrEmpty(text)) return text;
        text = KeyPattern.Replace(text, m => Key(m.Groups[1].Value));
        return IconPattern.Replace(text, m => Icon(m.Groups[1].Value));
    }
}
