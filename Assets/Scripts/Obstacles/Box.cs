using UnityEngine;

/// <summary>
/// 箱。重力のまま滑る物体で、スイッチやボタンを押せる。
/// プレイヤーは面をつかむが、箱はつかまない。斜め重力では床を滑って角に寄る。
/// 動きは SlidingBody が計算し、物理エンジンには任せない（毎回同じ結果になる）。
/// </summary>
[RequireComponent(typeof(Rigidbody2D))]
[RequireComponent(typeof(BoxCollider2D))]
public class Box : MonoBehaviour
{
    [Tooltip("箱を止める相手。壁（Ground）とプレイヤー")]
    [SerializeField] private LayerMask blockingLayers = (1 << 8) | (1 << 9);

    private Rigidbody2D rb;
    private BoxCollider2D boxCollider;
    private SlidingBody body;

    private void Awake()
    {
        rb = GetComponent<Rigidbody2D>();
        boxCollider = GetComponent<BoxCollider2D>();
        rb.bodyType = RigidbodyType2D.Kinematic;
        rb.constraints = RigidbodyConstraints2D.FreezeRotation;

        float half = boxCollider.size.x * Mathf.Abs(transform.lossyScale.x) * 0.5f;
        var world = new PhysicsSurfaceWorld(blockingLayers, boxCollider);
        body = new SlidingBody(world, half, GameTuning.Instance.skin, GameTuning.Instance.maxFallSpeed);
        body.Reset(transform.position);
    }

    private void OnEnable()
    {
        if (body != null) body.Reset(transform.position);
    }

    private void FixedUpdate()
    {
        Vector2 gravity = GravityController.Instance != null
            ? GravityController.Instance.CombinedGravity
            : Physics2D.gravity;

        // 位置は Transform を正とする（リトライなど外からの移動にそのまま従う）
        Vector2 current = transform.position;
        if ((current - body.Position).sqrMagnitude > 1e-6f) body.Reset(current);

        body.Step(gravity, Time.fixedDeltaTime);
        transform.position = new Vector3(body.Position.x, body.Position.y, transform.position.z);
    }
}
