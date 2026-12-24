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
    [Tooltip("空中にいる間だけ出す軌跡（任意）")]
    [SerializeField] private TrailRenderer trail;

    private Rigidbody2D rb;
    private BoxCollider2D boxCollider;
    private PlayerSkins.Skin skin;
    private TrajectoryPreview[] previews;
    private GameTuning tuning;
    private SurfaceMotor motor;
    private PhysicsSurfaceWorld surfaces;
    private float half;

    private float horizontalInput;
    private bool slowInput;
    private Vector2 lastGravity;
    private bool hasLastGravity;
    private float pauseTimer;
    private Vector2 visualOffset;
    private bool automated;
    private float automatedMove;
    private bool automatedSlow;
    private float squash;          // 正: つぶれる（着地）、負: 伸びる（ジャンプ）
    private float deathTime;
    private const float DeathAnimTime = 0.25f;
    private bool celebrating;
    private Vector2 celebrateFrom;
    private Vector2 celebrateTarget;
    private float celebrateTime;
    private bool celebrateLanded;
    private const float CelebrateSlideTime = 0.12f;
    private Vector3 visualBaseScale = Vector3.one;

    public bool IsGrounded => motor != null && motor.Grounded;
    public bool IsZeroGravity { get; private set; }
    public bool IsInGoal { get; private set; }
    public bool IsAlive { get; private set; } = true;

    /// <summary>立っている面の法線（面から離れる向き）</summary>
    public Vector2 SurfaceNormal => motor != null ? motor.Normal : Vector2.up;

    /// <summary>重力が変わった直後などで動きを止めているか</summary>
    public bool IsPaused => pauseTimer > 0f;

    /// <summary>いま押している左右（-1 / 0 / 1）</summary>
    public float MoveInput => horizontalInput;

    /// <summary>当たり判定の箱の半分の大きさ</summary>
    public float Half => half;

    /// <summary>向いている側（-1 / 1）。最後に歩いた向き</summary>
    public float Facing => spriteRenderer != null && spriteRenderer.flipX ? -1f : 1f;

    // 動きは1秒に50コマで計算する。画面は60コマ以上で描くので、そのまま描くと同じ位置が2回続くコマが混じる。
    // 入れると、前のコマと今のコマの間をつないで描く。当たりと計算は変わらない。見た目は最大0.02秒遅れる。
    // 試し中なので、ふだんは切ってある。F4 で切り替える（2026-12-24）
    public static bool SmoothMotion { get; set; }

    private Vector2 tickFrom;
    private Vector2 tickTo;

    /// <summary>描く位置。計算の位置は transform.position</summary>
    public Vector2 ViewPosition
    {
        get
        {
            Vector2 now = transform.position;
            // リトライなど外から動かされたときは、つながずにその場所へ出す
            if (!SmoothMotion || !IsAlive || celebrating || (now - tickTo).sqrMagnitude > 1e-6f) return now;
            return Vector2.Lerp(tickFrom, tickTo, Mathf.Clamp01((Time.time - Time.fixedTime) / Time.fixedDeltaTime));
        }
    }

    private void Awake()
    {
        rb = GetComponent<Rigidbody2D>();
        boxCollider = GetComponent<BoxCollider2D>();
        rb.bodyType = RigidbodyType2D.Kinematic;
        rb.freezeRotation = true;

        if (spriteRenderer == null) spriteRenderer = GetComponentInChildren<SpriteRenderer>();
        if (visual != null) visualBaseScale = visual.localScale;

        tuning = GameTuning.Instance;
        half = boxCollider.size.x * Mathf.Abs(transform.lossyScale.x) * 0.5f;
        surfaces = new PhysicsSurfaceWorld(groundLayer);
        motor = new SurfaceMotor(surfaces, half, tuning);
        motor.Reset(transform.position);
    }

    private void OnEnable()
    {
        ResetMotion();
    }

    private void Start()
    {
        ApplySkin();
        // 面に入ったときとやり直したとき、その場でぽんと出てくる（2026-12-22）
        appearStart = Time.time;
        Effects.Ring(transform.position, BodyColor, 12, 5f, 0.35f, 0.13f);
    }

    private float appearStart = -10f;
    private const float AppearTime = 0.3f;

    /// <summary>出てくるときの大きさ。0 から少し行き過ぎて 1 に戻る</summary>
    private float AppearScale()
    {
        float a = Mathf.Clamp01((Time.time - appearStart) / AppearTime);
        if (a >= 1f) return 1f;
        const float c1 = 1.9f, c3 = c1 + 1f;
        float x = a - 1f;
        return 1f + c3 * x * x * x + c1 * x * x;
    }

    /// <summary>
    /// 選んであるスキンの形と色にする。軌跡と着地点の影も同じ色にする
    /// </summary>
    private void ApplySkin()
    {
        PlayerSkins skins = PlayerSkins.Instance;
        skin = skins != null ? skins.Get(skins.Selected) : null;
        previews = GetComponentsInChildren<TrajectoryPreview>(true);
        if (skin == null) return;
        if (spriteRenderer != null && skin.sprite != null) spriteRenderer.sprite = skin.sprite;
        foreach (TrajectoryPreview preview in previews) preview.SetMarkerSprite(skin.sprite);
        Tint(BodyColor);
    }

    /// <summary>いまの体の色。スキンが無いときはテーマのプレイヤーの色</summary>
    public Color BodyColor => skin != null ? PlayerSkins.Instance.ColorOf(skin, Time.unscaledTime) : VisualTheme.Instance.player;

    private void Tint(Color color)
    {
        if (spriteRenderer != null)
        {
            Color c = color;
            c.a = spriteRenderer.color.a;
            spriteRenderer.color = c;
        }
        if (trail != null)
        {
            trail.startColor = new Color(color.r, color.g, color.b, trail.startColor.a);
            trail.endColor = new Color(color.r, color.g, color.b, trail.endColor.a);
        }
        if (previews != null)
        {
            foreach (TrajectoryPreview preview in previews) preview.SetMarkerColor(color);
        }
    }

    private void ResetMotion()
    {
        if (motor == null) return;
        motor.Reset(transform.position);
        tickFrom = tickTo = transform.position;
        horizontalInput = 0f;
        hasLastGravity = false;
        pauseTimer = 0f;
        visualOffset = Vector2.zero;
        squash = 0f;
        celebrating = false;
        if (trail != null) trail.Clear();
    }

    private void Update()
    {
        if (!IsAlive || Time.timeScale == 0f) return;
        PlayerStats.Tick(Time.deltaTime);

        horizontalInput = 0f;
        if (automated) horizontalInput = automatedMove;
        else horizontalInput = GameInput.Horizontal;
        slowInput = automated ? automatedSlow : GameInput.Slow;

        if (horizontalInput != 0f && spriteRenderer != null)
        {
            spriteRenderer.flipX = horizontalInput < 0f;
        }

        // 扉に入るキー（S / ↓）はジャンプと分けてある。扉の前でも普通に跳べる
        if (GameInput.JumpDown)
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
        if (!IsAlive || celebrating) return;

        tickFrom = tickTo = transform.position;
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
        tickTo = transform.position;

        // 角をよけて横へずれた分は、見た目だけ元の所から短い時間で寄せる。体が一瞬で飛んで見えるのを防ぐ（2026-12-24）
        visualOffset -= events.Nudge;
        tickFrom += events.Nudge;

        if (StandingOnSpikes())
        {
            Die();
            return;
        }

        Color dust = VisualTheme.Instance.standableEdge;
        dust.a = 0.7f;

        if (events.Jumped)
        {
            PlayerStats.Add(PlayerStats.Kind.Jumps);
            AudioManager.Instance?.PlayJump();
            squash = -0.8f;
            // 蹴った面から、跳ぶ向きの逆へ粒を出す
            Vector2 feet = motor.Position - motor.Normal * half;
            Effects.Burst(feet, dust, 5, 3.5f, 0.3f, 0.14f, -motor.Velocity, 70f);
        }
        if (events.Landed)
        {
            squash = Mathf.Clamp(events.LandingSpeed / 15f, 0.3f, 1f);
            AudioManager.Instance?.PlayLand(Mathf.Clamp(events.LandingSpeed / 20f, 0.25f, 1f));
            // 着地した面に沿って左右へ粒を出す
            Vector2 n = motor.Normal;
            Vector2 feet = motor.Position - n * half;
            Vector2 along = new Vector2(n.y, -n.x);
            Effects.Burst(feet, dust, 3, 4f, 0.28f, 0.13f, along + n * 0.3f, 40f);
            Effects.Burst(feet, dust, 3, 4f, 0.28f, 0.13f, -along + n * 0.3f, 40f);
            if (events.LandingSpeed > 18f) GravityCamera.Shake(0.07f, 0.12f);
        }
    }

    private void LateUpdate()
    {
        if (skin != null && skin.rainbow) Tint(BodyColor);

        if (trail != null)
        {
            trail.emitting = IsAlive && !celebrating && motor != null && !motor.Grounded;
        }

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

        if (!IsAlive)
        {
            // やられたら少しふくらんで消える
            float k = Mathf.Clamp01((Time.time - deathTime) / DeathAnimTime);
            visual.localScale = visualBaseScale * (1f + 0.8f * k);
            SetVisualAlpha(1f - k);
            return;
        }

        if (celebrating)
        {
            UpdateCelebration(rotation);
            return;
        }

        Vector2 gravity = GetCurrentGravity();
        Vector2 target = Vector2.zero;
        if (motor.Grounded && gravity.sqrMagnitude >= 0.01f)
        {
            Vector2 up = -gravity.normalized;
            float cos = Mathf.Max(0.3f, Vector2.Dot(motor.Normal, up));
            float sink = half * (1f / cos - 1f);
            target = -up * Mathf.Min(sink, WallRoom(up, rotation, sink));
        }
        visualOffset = Vector2.Lerp(visualOffset, target, 1f - Mathf.Exp(-20f * Time.deltaTime));

        // つぶれ・伸び。つぶれたぶん足元へ寄せて、浮いて見えないようにする
        squash = Mathf.Lerp(squash, 0f, 1f - Mathf.Exp(-12f * Time.deltaTime));
        float stretch = 0.25f * squash;
        Vector3 scale = visualBaseScale * AppearScale();
        scale.x *= 1f + stretch;
        scale.y *= 1f - stretch;
        Vector2 screenUp = rotation * Vector3.up;
        Vector2 squashOffset = -screenUp * (half * stretch);

        visual.rotation = rotation;
        visual.localScale = scale;
        Vector3 view = ViewPosition;
        view.z = transform.position.z;
        visual.position = view + (Vector3)(visualOffset + squashOffset);
        if (trail != null && trail.transform != transform) trail.transform.position = view;
    }

    /// <summary>
    /// 斜めの面では見た目を重力の向きへずらして面に付ける。下り側に壁があると、ずらした見た目が壁にめり込む（2-16 の隅）。
    /// 下り側の壁にめり込まない所まで、重力の向きへずらせる長さを返す。負なら見た目を持ち上げる
    /// </summary>
    private float WallRoom(Vector2 up, Quaternion rotation, float sink)
    {
        Vector2 n = motor.Normal;
        Vector2 downhill = -up - n * Vector2.Dot(-up, n);
        if (downhill.sqrMagnitude < 0.0001f) return sink;
        const float skin = 0.02f;
        if (!surfaces.BoxCast(motor.Position, half - skin, downhill.normalized, sink + 1f, out float hit, out Vector2 wall)) return sink;
        float cos = Vector2.Dot(wall, up);
        if (cos < 0.01f) return sink;
        // 画面に合わせて回した四角が、壁の向きにどれだけ張り出すか
        Vector2 sx = rotation * Vector3.right, sy = rotation * Vector3.up;
        float reach = half * (Mathf.Abs(Vector2.Dot(wall, sx)) + Mathf.Abs(Vector2.Dot(wall, sy)));
        return (Mathf.Max(0f, hit - skin) + half - reach) / cos;
    }

    /// <summary>
    /// ゴールの演出。ゴールのまん中へ寄ってから、画面の上へ1回はねる。回したり縮めたりはしない
    /// </summary>
    private void UpdateCelebration(Quaternion rotation)
    {
        float t = Time.time - celebrateTime;
        Vector2 screenUp = rotation * Vector3.up;

        float slide = Mathf.Clamp01(t / CelebrateSlideTime);
        slide = 1f - (1f - slide) * (1f - slide);
        Vector2 position = Vector2.Lerp(celebrateFrom, celebrateTarget, slide);

        // はねている間は上下の速さに合わせて縦に伸ばす。降りたら少しつぶして戻す
        float hopTime = Mathf.Max(0.05f, tuning.goalHopTime);
        float hop = (t - CelebrateSlideTime) / hopTime;
        float stretch = 0f;
        if (hop > 0f && hop < 1f)
        {
            position += screenUp * (4f * hop * (1f - hop) * tuning.goalHopHeight);
            stretch = 0.22f * Mathf.Abs(1f - 2f * hop);
        }
        else if (hop >= 1f)
        {
            if (!celebrateLanded)
            {
                celebrateLanded = true;
                AudioManager.Instance?.PlayLand(0.5f);
                Effects.Ring(celebrateTarget, VisualTheme.Instance.goal, 16, 9f, 0.55f, 0.2f);
                Effects.Ring(celebrateTarget, BodyColor, 10, 4.5f, 0.4f, 0.14f);
                GravityCamera.Shake(0.12f, 0.18f);
            }
            float since = t - CelebrateSlideTime - hopTime;
            stretch = -0.3f * Mathf.Exp(-14f * since);
        }

        Vector3 scale = visualBaseScale;
        scale.x *= 1f - stretch;
        scale.y *= 1f + stretch;

        Vector3 placed = position + screenUp * (half * stretch);
        placed.z = transform.position.z;
        visual.rotation = rotation;
        visual.localScale = scale;
        visual.position = placed;
    }

    /// <summary>
    /// 今ジャンプしたらどこへ飛ぶか。予告線の表示に使う
    /// </summary>
    public bool PredictJump(List<Vector2> points, int maxSteps, out Vector2 landNormal)
    {
        return PredictJump(horizontalInput, points, maxSteps, out landNormal);
    }

    /// <summary>
    /// その向き（-1 / 0 / 1）を押しながら今ジャンプしたらどこへ飛ぶか。
    /// 歩きは押した瞬間に最高速になるので、立ち止まっていても同じ軌道になる
    /// </summary>
    public bool PredictJump(float move, List<Vector2> points, int maxSteps, out Vector2 landNormal)
    {
        landNormal = Vector2.zero;
        if (motor == null || !IsAlive)
        {
            points.Clear();
            return false;
        }

        motor.Position = transform.position;
        return motor.PredictJump(move, slowInput, 0f, GetCurrentGravity(), Time.fixedDeltaTime, maxSteps,
            points, out landNormal);
    }

    private void SetVisualAlpha(float alpha)
    {
        if (spriteRenderer == null) return;
        Color c = spriteRenderer.color;
        c.a = alpha;
        spriteRenderer.color = c;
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
        SetAutomation(move, false);
    }

    /// <summary>自動操作。slow を true にすると、Shift を押したときと同じゆっくり歩きになる</summary>
    public void SetAutomation(float move, bool slow)
    {
        automated = true;
        automatedSlow = slow;
        slowInput = slow;
        automatedMove = Mathf.Clamp(move, -1f, 1f);
        // すぐに反映する。Update を待つと、同じコマで出した跳びが「その場跳び」になることがある
        horizontalInput = automatedMove;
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

    /// <summary>
    /// ゴールに入った。その場で動きを止め、ゴールのまん中ではねる演出を始める
    /// </summary>
    public void EnterGoal(Vector2 goalPosition)
    {
        if (IsInGoal || !IsAlive) return;
        IsInGoal = true;
        celebrating = true;
        celebrateLanded = false;
        celebrateFrom = visual != null ? (Vector2)visual.position : (Vector2)transform.position;
        celebrateTarget = goalPosition;
        celebrateTime = Time.time;
        Effects.Ring(goalPosition, VisualTheme.Instance.goal, 12, 6.5f, 0.45f, 0.18f);
        Effects.Ring(goalPosition, VisualTheme.Instance.goal, 20, 11f, 0.6f, 0.12f);
    }

    private readonly Collider2D[] footHits = new Collider2D[4];
    private ContactFilter2D footFilter;
    private bool footFilterReady;

    /// <summary>
    /// 立っている足場が、全部トゲにおおわれた面だけか。トゲの下の床の角に斜めの重力で乗ると、
    /// 体がトゲのマスに入るのにトゲの当たりに届かず、止まってしまう（2026-12-13、3-5）。そのときはやられる。
    /// 足の先のマスの列のうち、体と重なる壁を見る。箱が1つでもあれば立てる。tools/stage_check/stage.py の on_covered と同じ
    /// </summary>
    private bool StandingOnSpikes()
    {
        return motor != null && motor.Grounded && CoveredBySpikes(motor.Position, motor.Normal);
    }

    /// <summary>
    /// p に立ち、立っている面の法線が normal のとき、足場が全部トゲにおおわれているか。予告線も着地点で使う
    /// </summary>
    public bool CoveredBySpikes(Vector2 p, Vector2 normal)
    {
        if (!footFilterReady)
        {
            footFilter = new ContactFilter2D();
            footFilter.SetLayerMask(groundLayer);
            footFilter.useTriggers = false;
            footFilterReady = true;
        }

        Vector2Int n = Vector2Int.RoundToInt(normal);
        Vector2Int t = new Vector2Int(n.y, -n.x);
        int depth = Mathf.RoundToInt(p.x * n.x + p.y * n.y - half - 0.5f);
        float along = p.x * t.x + p.y * t.y;
        const float edge = 0.03f;
        float lo = along - half + edge;
        float hi = along + half - edge;
        bool found = false;
        for (int k = Mathf.FloorToInt(lo + 0.5f); k <= Mathf.FloorToInt(hi + 0.5f); k++)
        {
            if (k + 0.5f <= lo || k - 0.5f >= hi) continue;
            Vector2Int c = n * depth + t * k;
            int count = Physics2D.OverlapPoint(c, footFilter, footHits);
            bool solid = false;
            for (int i = 0; i < count; i++)
            {
                if (footHits[i] == null || footHits[i].transform == transform) continue;
                if (footHits[i].GetComponentInParent<Box>() != null) return false;
                solid = true;
            }
            if (!solid) continue;
            if (!Spike.At(c + n)) return false;
            found = true;
        }
        return found;
    }

    public void ExitGoal()
    {
        if (!celebrating) IsInGoal = false;
    }

    public void Die()
    {
        if (!IsAlive) return;
        IsAlive = false;
        deathTime = Time.time;
        PlayerStats.Add(PlayerStats.Kind.Deaths);
        PlayerStats.Save();
        AudioManager.Instance?.PlayDeath();
        Effects.Burst(transform.position, BodyColor, 18, 9f, 0.5f, 0.24f);
        Effects.Ring(transform.position, VisualTheme.Instance.hazard, 14, 7f, 0.4f, 0.14f);
        GravityCamera.Shake(0.26f, 0.3f);
        // 当たった瞬間を一瞬止め、赤く光らせる（2026-12-22）
        Effects.HitStop(GameTuning.Instance.deathHitStop);
        Atmosphere.Flash(VisualTheme.Instance.hazard, 0.28f, 0.3f);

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
        SetVisualAlpha(1f);
        if (visual != null) visual.localScale = visualBaseScale;
        ResetMotion();
    }
}
