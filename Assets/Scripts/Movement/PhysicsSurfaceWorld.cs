using UnityEngine;

/// <summary>
/// Physics2D のコライダーを相手にした判定
/// </summary>
public sealed class PhysicsSurfaceWorld : ISurfaceWorld
{
    private ContactFilter2D filter;
    private readonly RaycastHit2D[] hits = new RaycastHit2D[8];

    public PhysicsSurfaceWorld(LayerMask groundLayer)
    {
        filter = new ContactFilter2D();
        filter.SetLayerMask(groundLayer);
        filter.useTriggers = false;
    }

    public bool BoxCast(Vector2 origin, float half, Vector2 direction, float distance, out float hitDistance, out Vector2 hitNormal)
    {
        hitDistance = distance;
        hitNormal = Vector2.zero;

        Vector2 size = new Vector2(half * 2f, half * 2f);
        int count = Physics2D.BoxCast(origin, size, 0f, direction, filter, hits, distance);

        bool found = false;
        float nearest = float.MaxValue;
        for (int i = 0; i < count; i++)
        {
            Vector2 n = SnapToAxis(hits[i].normal);
            if (Vector2.Dot(n, direction) > -0.5f) continue; // 進む向きをふさぐ面だけ見る
            if (hits[i].distance < nearest)
            {
                nearest = hits[i].distance;
                hitNormal = n;
                found = true;
            }
        }

        if (found) hitDistance = nearest;
        return found;
    }

    private static Vector2 SnapToAxis(Vector2 v)
    {
        if (Mathf.Abs(v.x) > Mathf.Abs(v.y)) return new Vector2(Mathf.Sign(v.x), 0f);
        return new Vector2(0f, Mathf.Sign(v.y));
    }
}
