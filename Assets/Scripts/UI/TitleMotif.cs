using UnityEngine;

/// <summary>
/// タイトルの飾り。部屋の枠が45°ずつ傾いていく。ゲームの中身（重力を足すと世界が傾く）を動きで見せる。
/// 中の顔は、傾いた枠のいちばん低い所へ落ちて、着くとつぶれる（2026-12-22）。
/// </summary>
public class TitleMotif : MonoBehaviour
{
    [Tooltip("次に傾くまでの間隔（秒）")]
    [SerializeField] private float interval = 2.2f;
    [Tooltip("傾くのにかける時間（秒）")]
    [SerializeField] private float turnTime = 0.55f;
    [Tooltip("1回に傾く角度")]
    [SerializeField] private float step = 45f;

    [Header("中の顔")]
    [Tooltip("枠の中で落ちる顔。枠と同じ親に置き、枠のまん中から始める")]
    [SerializeField] private RectTransform face;
    [Tooltip("枠の内側の半分の大きさ（枠の線を除く）")]
    [SerializeField] private float innerHalf = 64f;
    [SerializeField] private float fallGravity = 2600f;
    [SerializeField] private float landSquash = 0.28f;

    private RectTransform frame;
    private Vector2 faceOffset;
    private float faceVelocity;
    private float squash;
    private bool squashing;
    private Vector3 faceScale = Vector3.one;

    private float fromAngle;
    private float toAngle;
    private float timer;

    private void Awake()
    {
        frame = transform as RectTransform;
        if (face != null) faceScale = face.localScale;
    }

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
        float angle = Mathf.LerpUnclamped(fromAngle, toAngle, eased);
        transform.localRotation = Quaternion.Euler(0f, 0f, angle);
        UpdateFace(angle);
    }

    private void UpdateFace(float angle)
    {
        if (face == null || frame == null) return;
        float dt = Time.unscaledDeltaTime;
        float half = face.rect.width * 0.5f;
        Vector2 rest = RestPoint(angle, half, faceOffset.x);

        // 枠の低い所より上にいれば落ちる。枠の辺に押されたら、そのまま押し上げられる
        if (faceOffset.y > rest.y + 0.5f)
        {
            faceVelocity -= fallGravity * dt;
            faceOffset.y += faceVelocity * dt;
            if (faceOffset.y <= rest.y)
            {
                faceOffset.y = rest.y;
                squash = Mathf.Clamp01(-faceVelocity / 900f) * landSquash;
                faceVelocity = 0f;
            }
        }
        else
        {
            faceOffset.y = rest.y;
            faceVelocity = 0f;
        }
        faceOffset.x = Mathf.Lerp(faceOffset.x, rest.x, 1f - Mathf.Exp(-14f * dt));

        squash = Mathf.Lerp(squash, 0f, 1f - Mathf.Exp(-12f * dt));
        face.anchoredPosition = frame.anchoredPosition + faceOffset + new Vector2(0f, -half * squash);
        // 大きさはつぶれている間だけ決める。スキンを選んだときの膨らみ（SkinPicker の Effects.Pop）とぶつけない
        if (squash > 0.002f)
        {
            face.localScale = new Vector3(faceScale.x * (1f + squash), faceScale.y * (1f - squash), faceScale.z);
            squashing = true;
        }
        else if (squashing)
        {
            face.localScale = faceScale;
            squashing = false;
        }
    }

    /// <summary>
    /// 傾いた枠の中で、顔（傾かない四角）が収まるいちばん低い所。底が平らなら、今の横の位置に近い所を選ぶ
    /// </summary>
    private Vector2 RestPoint(float angle, float half, float nearX)
    {
        float rad = angle * Mathf.Deg2Rad;
        var normals = new Vector2[4];
        for (int i = 0; i < 4; i++)
        {
            float a = rad + i * Mathf.PI * 0.5f;
            normals[i] = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
        }

        Vector2 best = Vector2.zero;
        float bestY = float.MaxValue;
        float bestDx = float.MaxValue;
        for (int s = -60; s <= 60; s++)
        {
            float x = innerHalf * 1.42f * s / 60f;
            float yMin = float.MinValue, yMax = float.MaxValue;
            foreach (Vector2 n in normals)
            {
                // x*n.x + y*n.y + half*(|n.x|+|n.y|) <= innerHalf
                float room = innerHalf - half * (Mathf.Abs(n.x) + Mathf.Abs(n.y)) - x * n.x;
                if (Mathf.Abs(n.y) < 1e-4f) { if (room < 0f) { yMin = 1f; yMax = 0f; } continue; }
                if (n.y > 0f) yMax = Mathf.Min(yMax, room / n.y);
                else yMin = Mathf.Max(yMin, room / n.y);
            }
            if (yMin > yMax) continue;
            float dx = Mathf.Abs(x - nearX);
            if (yMin < bestY - 0.5f || (yMin < bestY + 0.5f && dx < bestDx))
            {
                bestY = yMin;
                bestDx = dx;
                best = new Vector2(x, yMin);
            }
        }
        return bestY == float.MaxValue ? Vector2.zero : best;
    }
}
