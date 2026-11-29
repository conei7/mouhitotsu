using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// プレイヤーキャラクター。
/// 動きの計算は SurfaceMotor に任せ、ここは入力・表示・他のオブジェクトとのやり取りだけを持つ。
/// 当たり判定の箱は回さない。見た目（visual）だけを画面の向きに合わせて回す。
/// </summary>
[RequireComponent(typeof(Rigidbody2D), typeof(BoxCollider2D))]
public class CharacterBase : MonoBehaviour
{
    [Header("Ground")]
    [SerializeField] private LayerMask groundLayer;

    [Header("References")]
    [SerializeField] private SpriteRenderer spriteRenderer;
    [Tooltip("回転させる見た目の親。未設定なら自分自身を回す")]
    [SerializeField] private Transform visual;

    private Rigidbody2D rb;
    private BoxCollider2D boxCollider;
    private GameTuning tuning;
    private SurfaceMotor motor;
    private float half;

    private float horizontalInput;
    private bool slowInput;
    private Vector2 lastGravity;
    private bool hasLastGravity;
    private float pauseTimer;
    private Vector2 visualOffset;
    private bool automated;
    private float automatedMove;

    public bool IsGrounded => motor != null && motor.Grounded;
    public bool IsZeroGravity { get; private set; }
    public bool IsInGoal { get; private set; }
    public bool IsAlive { get; private set; } = true;

    /// <summary>立っている面の法線（面から離れる向き）</summary>
    public Vector2 SurfaceNormal => motor != null ? motor.Normal : Vector2.up;

    /// <summary>重力が変わった直後などで動きを止めているか</summary>
    public bool IsPaused => pauseTimer > 0f;

    private void Awake()
    {
        rb = GetComponent<Rigidbody2D>();
        boxCollider = GetComponent<BoxCollider2D>();
        rb.bodyType = RigidbodyType2D.Kinematic;
        rb.freezeRotation = true;

        if (spriteRenderer == null) spriteRenderer = GetComponentInChildren<SpriteRenderer>();

        tuning = GameTuning.Instance;
        half = boxCollider.size.x * Mathf.Abs(transform.lossyScale.x) * 0.5f;
        motor = new SurfaceMotor(new PhysicsSurfaceWorld(groundLayer), half, tuning);
        motor.Reset(transform.position);
    }

    private void OnEnable()
    {
        ResetMotion();
    }

    private void ResetMotion()
    {
        if (motor == null) return;
        motor.Reset(transform.position);
        horizontalInput = 0f;
        hasLastGravity = false;
        pauseTimer = 0f;
        visualOffset = Vector2.zero;
    }

    private void Update()
    {
        if (!IsAlive) return;

        horizontalInput = 0f;
        if (automated) horizontalInput = automatedMove;
        else if (Input.GetKey(KeyCode.A) || Input.GetKey(KeyCode.LeftArrow)) horizontalInput = -1f;
        else if (Input.GetKey(KeyCode.D) || Input.GetKey(KeyCode.RightArrow)) horizontalInput = 1f;
        slowInput = Input.GetKey(KeyCode.LeftShift) || Input.GetKey(KeyCode.RightShift);

        if (horizontalInput != 0f && spriteRenderer != null)
        {
            spriteRenderer.flipX = horizontalInput < 0f;
        }

        if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.UpArrow))
        {
            motor.QueueJump(0f);
        }
        else if (Input.GetKeyDown(KeyCode.Q))
        {
            motor.QueueJump(-1f);
            if (spriteRenderer != null) spriteRenderer.flipX = true;
        }
        else if (Input.GetKeyDown(KeyCode.E))
        {
            motor.QueueJump(1f);
            if (spriteRenderer != null) spriteRenderer.flipX = false;
        }
    }

    private void FixedUpdate()
    {
        if (!IsAlive) return;

        float dt = Time.fixedDeltaTime;
        Vector2 gravity = GetCurrentGravity();
        IsZeroGravity = gravity.sqrMagnitude < 0.01f;

        // 重力が変わったら少しだけ止める。画面が傾く間に状況を読めるようにする
        if (hasLastGravity && (gravity - lastGravity).sqrMagnitude > 0.01f)
        {
            pauseTimer = tuning.gravityChangePause;
        }
        lastGravity = gravity;
        hasLastGravity = true;

        if (pauseTimer > 0f)
        {
            pauseTimer -= dt;
            return;
        }

        // 位置は Transform を正とする（リトライなど外からの移動にそのまま従う）
        motor.Position = transform.position;
        SurfaceMotor.StepEvents events = motor.Step(horizontalInput, slowInput, gravity, dt);
        transform.position = new Vector3(motor.Position.x, motor.Position.y, transform.position.z);

        if (events.Jumped) AudioManager.Instance?.PlayJump();
    }

    private void LateUpdate()
    {
        UpdateVisual();
    }

    /// <summary>
    /// 見た目を画面の向きに合わせる。坂に立っているときは足元が面に付くようにずらす
    /// </summary>
    private void UpdateVisual()
    {
        Camera cam = Camera.main;
        Quaternion rotation = cam != null ? Quaternion.Euler(0f, 0f, cam.transform.eulerAngles.z) : Quaternion.identity;

        if (visual == null)
        {
            // 見た目用の子が無い場合は自分ごと回す
            transform.rotation = rotation;
            return;
        }

        Vector2 gravity = GetCurrentGravity();
        Vector2 target = Vector2.zero;
        if (motor.Grounded && gravity.sqrMagnitude >= 0.01f)
        {
            Vector2 up = -gravity.normalized;
            float cos = Mathf.Max(0.3f, Vector2.Dot(motor.Normal, up));
            target = -up * (half * (1f / cos - 1f));
        }
        visualOffset = Vector2.Lerp(visualOffset, target, 1f - Mathf.Exp(-20f * Time.deltaTime));

        visual.rotation = rotation;
        visual.position = transform.position + (Vector3)visualOffset;
    }

    /// <summary>
    /// 今ジャンプしたらどこへ飛ぶか。予告線の表示に使う
    /// </summary>
    public bool PredictJump(List<Vector2> points, int maxSteps, out Vector2 landNormal)
    {
        landNormal = Vector2.zero;
        if (motor == null || !IsAlive)
        {
            points.Clear();
            return false;
        }

        motor.Position = transform.position;
        return motor.PredictJump(horizontalInput, slowInput, 0f, GetCurrentGravity(), Time.fixedDeltaTime, maxSteps,
            points, out landNormal);
    }

    private Vector2 GetCurrentGravity()
    {
        if (GravityController.Instance != null)
        {
            return GravityController.Instance.CombinedGravity;
        }
        return Physics2D.gravity;
    }

    // ---- 動作確認用の自動操作（キーボードの代わりに外から入力を与える）

    /// <summary>左右入力を外から与える。move は -1〜1</summary>
    public void SetAutomation(float move)
    {
        automated = true;
        automatedMove = Mathf.Clamp(move, -1f, 1f);
    }

    /// <summary>自動操作をやめてキーボードに戻す</summary>
    public void ClearAutomation()
    {
        automated = false;
    }

    /// <summary>ジャンプ入力を外から与える。diagonal は -1 / 0 / 1</summary>
    public void AutomationJump(float diagonal)
    {
        if (motor != null) motor.QueueJump(diagonal);
    }

    public void EnterGoal() => IsInGoal = true;
    public void ExitGoal() => IsInGoal = false;

    public void Die()
    {
        if (!IsAlive) return;
        IsAlive = false;
        AudioManager.Instance?.PlayDeath();

        // テストプレイ中は EditorManager が死亡を検知してリトライする
        if (EditorManager.Instance != null && EditorManager.Instance.IsPlayMode)
        {
            return;
        }

        GameManager.Instance?.OnCharacterDied();
    }

    /// <summary>
    /// 復活（エディタのテストプレイ用）
    /// </summary>
    public void Revive()
    {
        IsAlive = true;
        IsInGoal = false;
        gameObject.SetActive(true);
        ResetMotion();
    }
}
