using UnityEngine;

/// <summary>
/// 一方通行の足場の印。コライダーと同じ物に付ける。
/// 立てる面は transform.up（回して向きを決める）。PhysicsSurfaceWorld がこれを見て、外側から面へ向かう動きだけを止める
/// </summary>
[RequireComponent(typeof(Collider2D))]
public sealed class OneWayBlock : MonoBehaviour
{
    private Collider2D ownCollider;

    /// <summary>立てる面の向き（上下左右のどれか）</summary>
    public Vector2 Face
    {
        get
        {
            Vector2 up = transform.up;
            if (Mathf.Abs(up.x) > Mathf.Abs(up.y)) return new Vector2(Mathf.Sign(up.x), 0f);
            return new Vector2(0f, Mathf.Sign(up.y));
        }
    }

    /// <summary>立てる面の位置（Face の向きの座標）</summary>
    public float FacePlane
    {
        get
        {
            if (ownCollider == null) ownCollider = GetComponent<Collider2D>();
            Bounds b = ownCollider.bounds;
            Vector2 face = Face;
            return Vector2.Dot(b.center, face) + Mathf.Abs(Vector2.Dot(b.extents, face));
        }
    }
}
