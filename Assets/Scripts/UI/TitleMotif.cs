using UnityEngine;

/// <summary>
/// タイトルの飾り。部屋の枠が45°ずつ傾いていく。ゲームの中身（重力を足すと世界が傾く）を動きで見せる。
/// </summary>
public class TitleMotif : MonoBehaviour
{
    [Tooltip("次に傾くまでの間隔（秒）")]
    [SerializeField] private float interval = 2.2f;
    [Tooltip("傾くのにかける時間（秒）")]
    [SerializeField] private float turnTime = 0.55f;
    [Tooltip("1回に傾く角度")]
    [SerializeField] private float step = 45f;

    private float fromAngle;
    private float toAngle;
    private float timer;

    private void Update()
    {
        timer += Time.unscaledDeltaTime;

        if (timer >= interval)
        {
            timer = 0f;
            fromAngle = toAngle;
            toAngle -= step;
        }

        // 行きすぎてから戻る動きで、がたんと傾いた感じを出す
        float k = Mathf.Clamp01(timer / turnTime);
        float eased = 1f + 2.70158f * Mathf.Pow(k - 1f, 3f) + 1.70158f * Mathf.Pow(k - 1f, 2f);
        transform.localRotation = Quaternion.Euler(0f, 0f, Mathf.LerpUnclamped(fromAngle, toAngle, eased));
    }
}
