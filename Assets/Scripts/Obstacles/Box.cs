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

        // 当たって止められた速さ。重力で増えるはずだった分も入れる
        Vector2 expected = body.Velocity + gravity * Time.fixedDeltaTime;
        body.Step(gravity, Time.fixedDeltaTime);
        transform.position = new Vector3(body.Position.x, body.Position.y, transform.position.z);

        Vector2 stopped = expected - body.Velocity;
        if (stopped.magnitude > ImpactSpeed) ShowImpact(stopped);
    }

    // これより速く当たったときだけ粒と音を出す。斜めの重力で壁に押しつけられているだけのときは出さない
    private const float ImpactSpeed = 6f;

    /// <summary>
    /// 勢いよく壁に当たった。当たった面から粒を出し、強いときは画面も少し揺らす（2026-12-22）
    /// </summary>
    private void ShowImpact(Vector2 stopped)
    {
        float speed = stopped.magnitude;
        Vector2 into = stopped / speed;
        float half = boxCollider.size.x * Mathf.Abs(transform.lossyScale.x) * 0.5f;
        Vector2 contact = body.Position + into * half;

        Color dust = VisualTheme.Instance.standableEdge;
        dust.a = 0.7f;
        int count = speed > 14f ? 6 : 4;
        Effects.Burst(contact, dust, count, 4f, 0.3f, 0.15f, -into, 150f);
        AudioManager.Instance?.PlayLand(Mathf.Clamp(speed / 24f, 0.2f, 0.7f));
        if (speed > 18f) GravityCamera.Shake(0.05f, 0.1f);
    }
}
