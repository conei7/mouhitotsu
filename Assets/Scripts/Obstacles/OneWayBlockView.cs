using UnityEngine;

/// <summary>
/// 一方通行の足場の見た目。立てる面に壁と同じ色の板を置き、反対側に通り抜ける向きの山形（∧）を並べる。
/// 板のふちは、いまの重力で立てるときだけ壁のふちと同じく光る。文字は出さない
/// </summary>
[RequireComponent(typeof(OneWayBlock))]
public class OneWayBlockView : MonoBehaviour
{
    private const float FadeSpeed = 10f;

    [SerializeField] private SpriteRenderer plank;
    [SerializeField] private SpriteRenderer edge;
    [Tooltip("通り抜ける向きを示す山形の棒")]
    [SerializeField] private SpriteRenderer[] arrows;
    [Tooltip("山形の濃さ。壁の色からふちの色へ寄せる割合")]
    [Range(0f, 1f)] [SerializeField] private float arrowTint = 0.35f;
    [Range(0f, 1f)] [SerializeField] private float arrowAlpha = 0.7f;

    private OneWayBlock block;
    private float alpha;

    private void Awake()
    {
        block = GetComponent<OneWayBlock>();
        VisualTheme theme = VisualTheme.Instance;
        if (plank != null) plank.color = theme.CurrentWall;
        Color arrowColor = Color.Lerp(theme.CurrentWall, theme.standableEdge, arrowTint);
        arrowColor.a = arrowAlpha;
        if (arrows != null)
        {
            foreach (SpriteRenderer r in arrows) if (r != null) r.color = arrowColor;
        }
        alpha = Standable() ? 1f : 0f;
        Apply();
    }

    private void Update()
    {
        float target = Standable() ? 1f : 0f;
        alpha = Mathf.Lerp(alpha, target, 1f - Mathf.Exp(-FadeSpeed * Time.deltaTime));
        Apply();
    }

    private bool Standable()
    {
        Vector2 gravity = GravityController.Instance != null
            ? GravityController.Instance.CombinedGravity
            : Physics2D.gravity;
        if (gravity.sqrMagnitude < 0.01f) gravity = Vector2.zero;
        return SurfaceMotor.Standable(block.Face, gravity);
    }

    private void Apply()
    {
        if (edge == null) return;
        Color c = VisualTheme.Instance.standableEdge;
        edge.color = new Color(c.r, c.g, c.b, c.a * alpha);
        bool visible = alpha > 0.01f;
        if (edge.enabled != visible) edge.enabled = visible;
    }
}
