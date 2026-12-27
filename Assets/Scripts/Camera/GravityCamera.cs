using UnityEngine;

/// <summary>
/// 重力がいつも画面の下になるようにカメラを回す。
/// 無重力では向きが決まらないので、プレイヤーが立っている面を画面の下にする。
/// </summary>
public class GravityCamera : MonoBehaviour
{
    [Header("Settings")]
    [Tooltip("回転のスムーズさ（大きいほど速い）")]
    [SerializeField] private float rotationSpeed = 8f;

    [Tooltip("プレイヤーを追従するか")]
    [SerializeField] private bool followPlayer = true;

    [Tooltip("追従のスムーズさ")]
    [SerializeField] private float followSpeed = 5f;

    [Header("Room")]
    [Tooltip("部屋全体を映すときの外側の余白（マス）")]
    [SerializeField] private float roomPadding = 1f;
    [Tooltip("拡大縮小のスムーズさ")]
    [SerializeField] private float zoomSpeed = 6f;

    [Header("Wide stage")]
    [Tooltip("広い面で、向いている側をどれだけ先に映すか（マス）")]
    [SerializeField] private float lookAhead = 2.5f;
    [Tooltip("先を映す位置へ寄る速さ")]
    [SerializeField] private float lookAheadSpeed = 2.5f;
    [Tooltip("広い面でプレイヤーを追う速さ（大きいほど遅れない）")]
    [SerializeField] private float wideFollowSpeed = 14f;
    [Tooltip("落ちている間、下をどれだけ先に映すか（マス）")]
    [SerializeField] private float fallLook = 3f;
    [Tooltip("下を映す位置へ寄る速さ")]
    [SerializeField] private float fallLookSpeed = 4f;
    [Tooltip("この速さ（マス/秒）より速く落ちているときだけ下を映す")]
    [SerializeField] private float fallLookMinSpeed = 6f;
    [Tooltip("面の外を映さないように寄せた後でも、プレイヤーを画面のふちからこれだけ離す（マス）")]
    [SerializeField] private float softMargin = 1.5f;
    [Tooltip("追う動きが遅れても、プレイヤーを画面のふちからこれだけ離す（マス）")]
    [SerializeField] private float hardMargin = 6f;
    [Tooltip("縦長の画面でも、プレイヤーの左右にこれだけは映す（マス）")]
    [SerializeField] private float minHalfWidth = 9f;
    [Tooltip("指で操作するとき、画面の下のボタンがおおう高さ（Canvas の単位）。面をボタンの裏に入れない")]
    [SerializeField] private float touchButtonHeight = 250f;
    [Tooltip("縦長の画面では、ボタンの上に1行のヒントを出す。その分の高さ（Canvas の単位）")]
    [SerializeField] private float touchHintHeight = 75f;
    [Tooltip("画面の下の左右のボタンが、画面のふちからおおう幅（Canvas の単位）")]
    [SerializeField] private float touchButtonWidth = 440f;
    [Tooltip("画面の右上のボタンの列がおおう高さ（Canvas の単位）")]
    [SerializeField] private float touchTopHeight = 130f;
    [Tooltip("画面の右上のボタンの列がおおう幅（Canvas の単位）")]
    [SerializeField] private float touchTopWidth = 535f;
    [Tooltip("広い面の初めに全体を映しておく秒数")]
    [SerializeField] private float overviewTime = 1.1f;

    [Header("References")]
    [SerializeField] private Transform player;

    private CharacterBase character;
    private Camera cam;
    private float targetRotation = 0f;
    private bool roomMode;
    private Vector2 roomCenter;
    private Vector2 roomSize;
    private bool wideMode;
    private float followSize = 7f;
    private float overviewLeft;
    private float look;
    private float lookDown;
    private Vector2 lastPlayer;
    private bool hasLastPlayer;
    private bool focusing;
    private Vector2 focusPoint;
    private float focusSize;

    /// <summary>
    /// 一か所を寄って映している間は true（関所が開く演出など）
    /// </summary>
    public bool Focusing => focusing;

    /// <summary>
    /// 広い面で全体を映している間は true。面の初めと、Tab か M を押している間
    /// </summary>
    public bool ShowingOverview { get; private set; }

    /// <summary>
    /// 広い面で、ふだん追うときの何倍まで引いて映しているか。全体図で1より大きくなる。一画面の面では1
    /// </summary>
    public static float ZoomOut
    {
        get
        {
            if (current == null || current.cam == null || !current.wideMode || current.followSize <= 0f) return 1f;
            return Mathf.Max(1f, current.cam.orthographicSize / current.WideEnough(current.followSize));
        }
    }

    private static GravityCamera current;
    private Vector3 basePosition;
    private Vector3 lastApplied;
    private bool hasBase;
    private float shakeAmplitude;
    private float shakeDuration;
    private float shakeTime;

    /// <summary>
    /// 画面を揺らす。amplitude はマス単位の最大のずれ、duration は秒
    /// </summary>
    public static void Shake(float amplitude, float duration)
    {
        if (current == null) return;
        if (amplitude < current.shakeAmplitude && current.shakeTime > 0f) return;
        current.shakeAmplitude = amplitude;
        current.shakeDuration = duration;
        current.shakeTime = duration;
    }

    private float punch;
    private float appliedPunch;
    private const float PunchDecay = 10f;

    /// <summary>
    /// 画面を一瞬だけ寄せて、すぐ戻す。amount は寄る割合（0.04 で4%）
    /// </summary>
    public static void Punch(float amount)
    {
        if (current == null || amount <= 0f) return;
        current.punch = Mathf.Max(current.punch, amount);
    }

    private void Awake()
    {
        cam = GetComponent<Camera>();
    }

    /// <summary>
    /// 部屋全体を映す。傾いても全体が入るように自動で引く
    /// </summary>
    public void FrameRoom(Vector2 center, Vector2 size)
    {
        roomMode = true;
        focusing = false;
        roomCenter = center;
        roomSize = size;
        PlaceForRoom();
    }

    /// <summary>
    /// point を size の大きさで映すように寄る。Release を呼ぶまで、部屋や追う動きより先に効く
    /// </summary>
    public void Focus(Vector2 point, float size)
    {
        focusing = true;
        focusPoint = point;
        focusSize = size;
    }

    /// <summary>
    /// Focus をやめて、前の映し方（部屋・広い面・追う）へ戻る
    /// </summary>
    public void Release()
    {
        focusing = false;
    }

    /// <summary>
    /// プレイヤーを追うモードに戻す
    /// </summary>
    public void FollowPlayer()
    {
        roomMode = false;
        wideMode = false;
    }

    /// <summary>
    /// 一画面に入らない広い面。初めに全体を映してから、プレイヤーへ寄って追う。
    /// 追っている間も、面の外はなるべく映さない
    /// </summary>
    public void FollowPlayer(Vector2 center, Vector2 size, float cameraSize)
    {
        roomMode = false;
        focusing = false;
        wideMode = true;
        roomCenter = center;
        roomSize = size;
        followSize = cameraSize;
        overviewLeft = overviewTime;
        look = 0f;
        lookDown = 0f;
        hasLastPlayer = false;
        PlaceForRoom();
    }

    /// <summary>部屋全体が入る大きさと位置へ、すぐに合わせる</summary>
    private void PlaceForRoom()
    {
        if (cam == null) cam = GetComponent<Camera>();
        if (cam != null) cam.orthographicSize = RequiredSize(targetRotation);
        Vector2 view = ClampToRoom(roomCenter);
        transform.position = new Vector3(view.x, view.y, transform.position.z);
        basePosition = transform.position;
        lastApplied = transform.position;
        hasBase = true;
    }

    /// <summary>
    /// その角度で部屋全体が画面に入る大きさ
    /// </summary>
    public float RequiredSize(float rotationDegrees)
    {
        float rad = rotationDegrees * Mathf.Deg2Rad;
        float sin = Mathf.Abs(Mathf.Sin(rad));
        float cos = Mathf.Abs(Mathf.Cos(rad));
        float halfHeight = (roomSize.x * sin + roomSize.y * cos) * 0.5f + roomPadding;
        float halfWidth = (roomSize.x * cos + roomSize.y * sin) * 0.5f + roomPadding;
        float aspect = cam != null ? cam.aspect : 16f / 9f;

        bottomShare = 0f;
        topShare = 0f;
        float plain = Mathf.Max(halfHeight, halfWidth / aspect);
        if (!ButtonShares(out float bottom, out float top)) return plain;

        // 左右のボタンの間に収まる面は、ボタンの高さを避けなくてよい。いちばん大きく映せる組を選ぶ
        float best = Mathf.Max(halfHeight / (1f - bottom - top), halfWidth / aspect);
        bottomShare = bottom;
        topShare = top;
        for (int i = 0; i < 3; i++)
        {
            float b = i == 1 ? bottom : 0f;
            float t = i == 2 ? top : 0f;
            float size = Mathf.Max(halfHeight / (1f - b - t), halfWidth / aspect);
            float unit = 2f * size * CanvasScale() / Screen.height;   // Canvas の1が何マスか
            float half = halfWidth - roomPadding - 1f;   // いちばん外の壁1マスは、ボタンにかかってよい
            if (b == 0f && half > size * aspect - touchButtonWidth * unit) continue;
            if (t == 0f && half > size * aspect - touchTopWidth * unit) continue;
            if (size >= best) continue;
            best = size;
            bottomShare = b;
            topShare = t;
        }
        return best;
    }

    /// <summary>
    /// 縦長の画面では、同じ大きさだと左右が狭くなる。minHalfWidth が入る所まで引く。16:9 では変わらない
    /// </summary>
    private float WideEnough(float size)
    {
        return cam != null && cam.aspect > 0f ? Mathf.Max(size, minHalfWidth / cam.aspect) : size;
    }

    private void Start()
    {
        FindPlayer();
    }

    private void OnEnable()
    {
        current = this;
        hasBase = false;
        FindPlayer();
    }

    private void FindPlayer()
    {
        if (player == null)
        {
            var playerObj = FindObjectOfType<CharacterBase>();
            if (playerObj != null)
            {
                player = playerObj.transform;
            }
        }

        character = player != null ? player.GetComponent<CharacterBase>() : null;
    }

    private void LateUpdate()
    {
        // 前のコマで寄せた分を外してから、いつもの大きさの計算をする
        if (cam != null && appliedPunch != 0f) cam.orthographicSize /= 1f - appliedPunch;
        appliedPunch = 0f;

        if (player == null) FindPlayer();

        // 外から位置を変えられた分は、追う位置に取り込む
        if (!hasBase)
        {
            basePosition = transform.position;
            hasBase = true;
        }
        else
        {
            basePosition += transform.position - lastApplied;
        }

        UpdateRotation();

        ShowingOverview = !focusing && wideMode && WantsOverview();

        if (focusing)
        {
            UpdateFocus();
        }
        else if (roomMode || ShowingOverview)
        {
            UpdateRoom();
        }
        else if (wideMode && player != null)
        {
            UpdateWide();
        }
        else if (followPlayer && player != null)
        {
            UpdatePosition();
        }

        ApplyShake();

        punch = Mathf.Lerp(punch, 0f, 1f - Mathf.Exp(-PunchDecay * Time.deltaTime));
        if (punch < 0.001f) punch = 0f;
        if (cam != null && punch > 0f)
        {
            appliedPunch = punch;
            cam.orthographicSize *= 1f - appliedPunch;
        }
    }

    private void ApplyShake()
    {
        Vector3 offset = Vector3.zero;
        if (shakeTime > 0f)
        {
            shakeTime -= Time.deltaTime;
            float k = Mathf.Clamp01(shakeTime / Mathf.Max(0.0001f, shakeDuration));
            float strength = shakeAmplitude * k * k * GameTuning.Instance.screenShake;
            offset = (Vector3)(Random.insideUnitCircle * strength);
        }

        transform.position = basePosition + offset;
        lastApplied = transform.position;
    }

    private void UpdateFocus()
    {
        Vector3 targetPos = new Vector3(focusPoint.x, focusPoint.y, basePosition.z);
        float t = 1f - Mathf.Exp(-followSpeed * Time.deltaTime);
        basePosition = Vector3.Lerp(basePosition, targetPos, t);
        if (cam != null)
        {
            float z = 1f - Mathf.Exp(-zoomSpeed * Time.deltaTime);
            cam.orthographicSize = Mathf.Lerp(cam.orthographicSize, cam.aspect < 1f ? WideEnough(focusSize) : focusSize, z);
        }
    }

    private void UpdateRoom()
    {
        float size = RequiredSize(targetRotation);
        Vector2 view = ClampToRoom(roomCenter);
        Vector3 targetPos = new Vector3(view.x, view.y, basePosition.z);
        float t = 1f - Mathf.Exp(-followSpeed * Time.deltaTime);
        basePosition = Vector3.Lerp(basePosition, targetPos, t);

        if (cam != null)
        {
            float z = 1f - Mathf.Exp(-zoomSpeed * Time.deltaTime);
            cam.orthographicSize = Mathf.Lerp(cam.orthographicSize, size, z);
        }
    }

    private void UpdateRotation()
    {
        Vector2 gravity = GravityController.Instance != null
            ? GravityController.Instance.CombinedGravity
            : Physics2D.gravity;

        if (gravity.sqrMagnitude >= 0.01f)
        {
            // 重力が画面の下
            targetRotation = Mathf.Atan2(gravity.x, -gravity.y) * Mathf.Rad2Deg;
        }
        else if (character != null && character.IsGrounded)
        {
            // 無重力: 立っている面が画面の下。空中では向きを保つ
            Vector2 feet = -character.SurfaceNormal;
            targetRotation = Mathf.Atan2(feet.x, -feet.y) * Mathf.Rad2Deg;
        }

        float currentRotation = transform.eulerAngles.z;
        float t = 1f - Mathf.Exp(-rotationSpeed * Time.deltaTime);
        float newRotation = Mathf.LerpAngle(currentRotation, targetRotation, t);
        transform.rotation = Quaternion.Euler(0, 0, newRotation);
    }

    // プレイヤーを描く位置。体と画面を同じ位置に合わせて動かす
    private Vector2 PlayerView => character != null ? character.ViewPosition : (Vector2)player.position;

    private void UpdatePosition()
    {
        Vector2 view = PlayerView;
        Vector3 targetPos = new Vector3(view.x, view.y, basePosition.z);
        float t = 1f - Mathf.Exp(-followSpeed * Time.deltaTime);
        basePosition = Vector3.Lerp(basePosition, targetPos, t);
    }

    /// <summary>
    /// 広い面で全体を映すかどうか。面の初めは少しの間だけ映し、動き出したらすぐやめる
    /// </summary>
    private bool WantsOverview()
    {
        if (Time.timeScale > 0f && GameInput.Overview) return true;
        if (overviewLeft <= 0f) return false;

        overviewLeft -= Time.deltaTime;
        if (character != null && (Mathf.Abs(character.MoveInput) > 0.01f || !character.IsGrounded))
        {
            // 着地の前に切れないよう、初めの一瞬は見ない
            if (overviewLeft < overviewTime - 0.3f) overviewLeft = 0f;
        }
        return overviewLeft > 0f;
    }

    private void UpdateWide()
    {
        if (cam != null)
        {
            float z = 1f - Mathf.Exp(-zoomSpeed * Time.deltaTime);
            cam.orthographicSize = Mathf.Lerp(cam.orthographicSize, Mathf.Min(WideEnough(followSize), RequiredSize(targetRotation)), z);
        }

        // 追っている間は、面のどの端でもボタンの裏に入れない
        ButtonShares(out bottomShare, out topShare);

        // 向いている側を少し先に映す
        float wanted = character != null ? character.Facing * lookAhead : 0f;
        look = Mathf.MoveTowards(look, wanted, lookAhead * lookAheadSpeed * Time.deltaTime);

        // 落ちている間は下を先に映す。着地する場所が、着く前に見える
        Vector2 playerPos = PlayerView;
        float dt = Mathf.Max(Time.deltaTime, 0.0001f);
        float falling = hasLastPlayer ? Vector2.Dot(lastPlayer - playerPos, GetScreenUp()) / dt : 0f;
        lastPlayer = playerPos;
        hasLastPlayer = true;
        bool inAir = character != null && !character.IsGrounded;
        float wantedDown = inAir && falling > fallLookMinSpeed ? fallLook : 0f;
        lookDown = Mathf.MoveTowards(lookDown, wantedDown, fallLook * fallLookSpeed * Time.deltaTime);

        Vector2 target = playerPos + GetScreenRight() * look - GetScreenUp() * lookDown;
        target = KeepPlayerInView(ClampToRoom(target), softMargin);

        float t = 1f - Mathf.Exp(-wideFollowSpeed * Time.deltaTime);
        Vector2 next = Vector2.Lerp(basePosition, target, t);

        // 追う動きが遅れても、プレイヤーを画面のまん中寄りから出さない
        // 面の外は映さない。傾いて両立しないときだけ、プレイヤーを映すほうを取る
        next = KeepPlayerInView(next, hardMargin);
        next = KeepPlayerInView(ClampToRoom(next), softMargin);
        basePosition = new Vector3(next.x, next.y, basePosition.z);
    }

    /// <summary>
    /// プレイヤーが画面のふちから playerMargin マス以内に入らない位置へ直す。縦は画面が狭いので、その6割で見る。
    /// 傾いているときは、面の外を映さない位置とプレイヤーを映す位置が両立しない。プレイヤーを映すほうを取る
    /// </summary>
    private Vector2 KeepPlayerInView(Vector2 target, float playerMargin)
    {
        if (cam == null || player == null) return target;

        Vector2 right = GetScreenRight();
        Vector2 up = GetScreenUp();
        Vector2 offset = PlayerView - target;
        float limitX = Mathf.Max(0f, cam.orthographicSize * cam.aspect - playerMargin);
        float limitY = Mathf.Max(0f, cam.orthographicSize - playerMargin * 0.6f);

        float x = Vector2.Dot(offset, right);
        float y = Vector2.Dot(offset, up);
        target += right * (x - Mathf.Clamp(x, -limitX, limitX));
        target += up * (y - Mathf.Clamp(y, -limitY, limitY));
        return target;
    }

    /// <summary>
    /// 画面が面の外へはみ出しすぎない位置に直す。画面の右と上の向きごとに、面の端が画面のふちより内に入らない所までにする。
    /// 傾いていないときは、面の外を映さない。傾いているときは画面の四すみが面の外に出るが、プレイヤーを追える。
    /// 面のほうが小さい向きは、まん中に合わせる
    /// </summary>
    private Vector2 ClampToRoom(Vector2 target)
    {
        if (cam == null) return target;

        // 2026-12-13 まで: 傾いた画面を囲む軸に沿った四角で寄せていた。斜めではその四角が面より大きくなり、
        // カメラが面のまん中へ引っぱられてプレイヤーを追わなかった
        Vector2 right = GetScreenRight();
        Vector2 up = GetScreenUp();
        float halfH = cam.orthographicSize;
        float halfW = halfH * cam.aspect;
        float roomX = roomSize.x * 0.5f + roomPadding;
        float roomY = roomSize.y * 0.5f + roomPadding;

        // 面を画面の右と上の向きへ映したときの、まん中からの長さ
        float reachX = roomX * Mathf.Abs(right.x) + roomY * Mathf.Abs(right.y);
        float reachY = roomX * Mathf.Abs(up.x) + roomY * Mathf.Abs(up.y);

        Vector2 offset = target - roomCenter;
        float x = Vector2.Dot(offset, right);
        float y = Vector2.Dot(offset, up);
        x = reachX <= halfW ? 0f : Mathf.Clamp(x, halfW - reachX, reachX - halfW);
        // ボタンの分だけ低い画面とみなす。面が入りきるならまん中に置き、ボタンにかかる分だけ寄せる
        float low = halfH - reachY - halfH * 2f * bottomShare;
        float high = reachY - halfH + halfH * 2f * topShare;
        y = low <= high ? Mathf.Clamp(y, low, high) : Mathf.Clamp(0f, high, low);
        return roomCenter + right * x + up * y;
    }

    // 今の映し方で避けている、下と上のボタンの高さ（画面の高さに対する割合）
    private float bottomShare;
    private float topShare;

    /// <summary>
    /// 画面の下と上のボタンが、画面の高さのうちどれだけをおおうか。指で操作していなければ false
    /// </summary>
    private bool ButtonShares(out float bottom, out float top)
    {
        bottom = 0f;
        top = 0f;
        if (!GameInput.TouchMode || Screen.height <= 0) return false;
        float unit = CanvasScale() / Screen.height;
        float height = touchButtonHeight + (Screen.height > Screen.width ? touchHintHeight : 0f);
        bottom = Mathf.Clamp(height * unit, 0f, 0.4f);
        top = Mathf.Clamp(touchTopHeight * unit, 0f, 0.2f);
        return true;
    }

    /// <summary>
    /// Canvas の1が何ピクセルか。1920x1080 を基準に、幅と高さを半分ずつ見て大きさを決めている
    /// </summary>
    private static float CanvasScale()
    {
        return Mathf.Sqrt(Screen.width / 1920f * (Screen.height / 1080f));
    }

    /// <summary>
    /// 画面の「右方向」をワールド座標で取得
    /// </summary>
    public Vector2 GetScreenRight()
    {
        float angle = transform.eulerAngles.z * Mathf.Deg2Rad;
        return new Vector2(Mathf.Cos(angle), Mathf.Sin(angle));
    }

    /// <summary>
    /// 画面の「上方向」をワールド座標で取得
    /// </summary>
    public Vector2 GetScreenUp()
    {
        float angle = transform.eulerAngles.z * Mathf.Deg2Rad;
        return new Vector2(-Mathf.Sin(angle), Mathf.Cos(angle));
    }
}
