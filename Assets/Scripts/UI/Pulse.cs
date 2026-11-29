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

    private void Awake()
    {
        baseScale = transform.localScale;
    }

    private void Update()
    {
        float s = 1f + Mathf.Sin(Time.time * scaleSpeed) * scaleAmount;
        transform.localScale = baseScale * s;
        transform.Rotate(0f, 0f, rotateSpeed * Time.deltaTime);
    }
}
