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

    [Header("References")]
    [SerializeField] private Transform player;

    private CharacterBase character;
    private Camera cam;
    private float targetRotation = 0f;
    private bool roomMode;
    private Vector2 roomCenter;
    private Vector2 roomSize;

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
        roomCenter = center;
        roomSize = size;
        transform.position = new Vector3(center.x, center.y, transform.position.z);
        if (cam == null) cam = GetComponent<Camera>();
        if (cam != null) cam.orthographicSize = RequiredSize(targetRotation);
    }

    /// <summary>
    /// プレイヤーを追うモードに戻す
    /// </summary>
    public void FollowPlayer()
    {
        roomMode = false;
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
        return Mathf.Max(halfHeight, halfWidth / aspect);
    }

    private void Start()
    {
        FindPlayer();
    }

    private void OnEnable()
    {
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
        if (player == null) FindPlayer();

        UpdateRotation();

        if (roomMode)
        {
            UpdateRoom();
        }
        else if (followPlayer && player != null)
        {
            UpdatePosition();
        }
    }

    private void UpdateRoom()
    {
        Vector3 targetPos = new Vector3(roomCenter.x, roomCenter.y, transform.position.z);
        float t = 1f - Mathf.Exp(-followSpeed * Time.deltaTime);
        transform.position = Vector3.Lerp(transform.position, targetPos, t);

        if (cam != null)
        {
            float z = 1f - Mathf.Exp(-zoomSpeed * Time.deltaTime);
            cam.orthographicSize = Mathf.Lerp(cam.orthographicSize, RequiredSize(targetRotation), z);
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

    private void UpdatePosition()
    {
        Vector3 targetPos = new Vector3(player.position.x, player.position.y, transform.position.z);
        float t = 1f - Mathf.Exp(-followSpeed * Time.deltaTime);
        transform.position = Vector3.Lerp(transform.position, targetPos, t);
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
