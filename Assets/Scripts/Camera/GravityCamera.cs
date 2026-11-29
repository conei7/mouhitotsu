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

    [Header("References")]
    [SerializeField] private Transform player;

    private CharacterBase character;
    private float targetRotation = 0f;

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

        if (followPlayer && player != null)
        {
            UpdatePosition();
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
