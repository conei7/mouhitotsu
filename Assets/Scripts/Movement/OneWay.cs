using UnityEngine;

/// <summary>
/// 一方通行の足場の決まり。プレイヤーの当たり（SurfaceMotor）と箱（SlidingBody）の両方が、ISurfaceWorld を通してこれを使う。
///
/// - 足場は1マスで、立てる面（face）を1つだけ持つ。向きは世界で決まっていて、重力を変えても変わらない。
/// - 当たるのは、立てる面へ外側から向かう動きだけ。ほかの向きの動きと、面より内側から動き出したときは通り抜ける。
/// - 上向きの足場なら、下や横からは抜けて上に立てる。重力を上へ回すと、同じ足場を裏から落ちて抜ける。
/// </summary>
public static class OneWay
{
    /// <summary>面の内側へこれより深く入っていたら、もう外側とは数えない</summary>
    public const float Tolerance = 0.005f;

    /// <summary>
    /// 一辺 2*half の箱を origin から direction へ動かすとき、face を立てる面に持つ足場に止められるか。
    /// facePlane は立てる面の位置（face の向きの座標）
    /// </summary>
    public static bool Blocks(Vector2 face, float facePlane, Vector2 origin, float half, Vector2 direction)
    {
        if (Vector2.Dot(direction, face) > -0.5f) return false;   // 面へ向かっていない
        float leading = Vector2.Dot(origin, face) - half;          // 箱の、面に近い側のふち
        return leading >= facePlane - Tolerance;
    }

    /// <summary>マップの記号から立てる面の向きを返す。一方通行の足場でなければ false</summary>
    public static bool TryGetFace(char symbol, out Vector2 face)
    {
        switch (symbol)
        {
            case 'T': face = Vector2.up; return true;
            case 'U': face = Vector2.down; return true;
            case '[': face = Vector2.left; return true;
            case ']': face = Vector2.right; return true;
            default: face = Vector2.zero; return false;
        }
    }
}
