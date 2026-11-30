using UnityEngine;

/// <summary>
/// ゆっくり拡大縮小と回転をくり返す。ゴールなど目立たせたいものに付ける
/// </summary>
public class Pulse : MonoBehaviour
{
    [SerializeField] private float scaleAmount = 0.08f;
    [SerializeField] private float scaleSpeed = 3f;
    [SerializeField] private float rotateSpeed = 40f;

    private Vector3 baseScale;
    private float kick;
    private const float KickDecay = 9f;

    private void Awake()
    {
        baseScale = transform.localScale;
    }

    private void Update()
    {
        kick = Mathf.Lerp(kick, 0f, 1f - Mathf.Exp(-KickDecay * Time.deltaTime));
        float s = 1f + Mathf.Sin(Time.time * scaleSpeed) * scaleAmount + kick;
        transform.localScale = baseScale * s;
        transform.Rotate(0f, 0f, rotateSpeed * Time.deltaTime);
    }

    /// <summary>
    /// 一瞬だけ大きくして、すぐ元の大きさへ戻す。触れた手応えに使う
    /// </summary>
    public void Kick(float amount)
    {
        kick = amount;
    }
}
