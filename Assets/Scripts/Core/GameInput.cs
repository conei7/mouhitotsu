using UnityEngine;

/// <summary>
/// キーボードと画面上のボタンを、同じ入口で読む。
/// 画面上のボタン（TouchButton）は、押している間のものは旗を立て、押した瞬間のものは Press を呼ぶ。
/// 押した瞬間は次のコマに1コマだけ伝える。UI の処理とほかのスクリプトのどちらが先に動いても取りこぼさない
/// </summary>
public static class GameInput
{
    public enum Action { Left, Right, Jump, Slow, Door, Overview, Retry, Pause }

    private static readonly bool[] held = new bool[8];
    private static readonly int[] pressFrame = { -1, -1, -1, -1, -1, -1, -1, -1 };

    /// <summary>演出の間は true にして、ポーズ以外の入力を止める（関所が開くときなど）</summary>
    public static bool Blocked { get; set; }

    /// <summary>画面上のボタンを出すかどうか。ブラウザのページやスマホの判定から入れる</summary>
    public static bool TouchWanted { get; set; }

    /// <summary>一度でも画面に触れたか。TouchControls が入れる</summary>
    public static bool Touched { get; set; }

    /// <summary>指で操作しているか。画面上のボタンを出し、キーの案内を出さない</summary>
    public static bool TouchMode => TouchWanted || Touched || (Input.touchSupported && Application.isMobilePlatform);

    public static void SetHeld(Action action, bool value) { held[(int)action] = value; }
    public static bool IsHeld(Action action) { return held[(int)action]; }
    public static void Press(Action action) { pressFrame[(int)action] = Time.frameCount + 1; }
    private static bool Pressed(Action action) { return pressFrame[(int)action] == Time.frameCount; }

    /// <summary>場面が変わるときに、押しっぱなしの旗を戻す。ゆっくりも切れる</summary>
    public static void ReleaseAll()
    {
        for (int i = 0; i < held.Length; i++) held[i] = false;
    }

    /// <summary>左右。左を先に見る</summary>
    public static float Horizontal
    {
        get
        {
            if (Blocked) return 0f;
            if (held[(int)Action.Left] || Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow)) return -1f;
            if (held[(int)Action.Right] || Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) return 1f;
            return 0f;
        }
    }

    public static bool Slow => !Blocked && (held[(int)Action.Slow] || Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift));
    public static bool SlowDown => !Blocked && (Pressed(Action.Slow) || Input.GetKeyDown(KeyCode.LeftShift) || Input.GetKeyDown(KeyCode.RightShift));

    public static bool JumpDown => !Blocked && (Pressed(Action.Jump)
        || Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.UpArrow));

    public static bool DoorDown => !Blocked && (Pressed(Action.Door)
        || Input.GetKeyDown(KeyCode.S) || Input.GetKeyDown(KeyCode.DownArrow) || Input.GetKeyDown(KeyCode.Return));

    public static bool Overview => !Blocked && (held[(int)Action.Overview] || Input.GetKey(KeyCode.Tab) || Input.GetKey(KeyCode.M));
    public static bool OverviewDown => !Blocked && (Pressed(Action.Overview) || Input.GetKeyDown(KeyCode.Tab) || Input.GetKeyDown(KeyCode.M));

    public static bool RetryDown => !Blocked && (Pressed(Action.Retry) || Input.GetKeyDown(KeyCode.R));
    public static bool PauseDown => Pressed(Action.Pause) || Input.GetKeyDown(KeyCode.Escape);
}
