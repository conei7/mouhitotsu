using UnityEngine;

/// <summary>
/// 箱のように、踏ん張らずに重力のまま滑る物体の動き。
/// プレイヤーと違って面をつかまないので、斜め重力では床の上を滑っていく。
/// 回転も跳ね返りもしない。当たった向きの速度だけが消える。
/// </summary>
public sealed class SlidingBody
{
    private readonly ISurfaceWorld world;
    private readonly float half;
    private readonly float skin;

    public Vector2 Position;
    public Vector2 Velocity;

    public SlidingBody(ISurfaceWorld world, float half, float skin)
    {
        this.world = world;
        this.half = half;
        this.skin = skin;
    }

    public void Reset(Vector2 position)
    {
        Position = position;
        Velocity = Vector2.zero;
    }

    public void Step(Vector2 gravity, float dt)
    {
        if (gravity.sqrMagnitude < 0.01f) gravity = Vector2.zero;

        Velocity += gravity * dt;
        Vector2 delta = Velocity * dt;
        MoveAxis(new Vector2(delta.x, 0f));
        MoveAxis(new Vector2(0f, delta.y));
    }

    private void MoveAxis(Vector2 delta)
    {
        float dist = delta.magnitude;
        if (dist < 1e-6f) return;

        Vector2 dir = delta / dist;
        if (!world.BoxCast(Position, half - skin, dir, dist + skin, out float hitDistance, out Vector2 hitNormal))
        {
            Position += delta;
            return;
        }

        Position += dir * Mathf.Max(0f, hitDistance - skin);
        Velocity -= Vector2.Dot(Velocity, hitNormal) * hitNormal;
    }
}
