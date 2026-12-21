using UnityEngine;

/// <summary>
/// ゴールを遠くからでも見つけられるようにする。後ろの光をゆっくり明滅させ、まわりから粒を吸い込む。
/// 部品は「Mouhitotsu/演出の部品を作る」が Goal.prefab に付ける
/// </summary>
public class GoalAura : MonoBehaviour
{
    [SerializeField] private SpriteRenderer glow;
    [Tooltip("光の濃さの下と上")]
    [SerializeField] private Vector2 glowAlpha = new Vector2(0.18f, 0.38f);
    [SerializeField] private float glowSpeed = 2.2f;
    [Tooltip("粒を吸い込む間隔（秒）")]
    [SerializeField] private float interval = 0.28f;
    [SerializeField] private int perBurst = 2;
    [SerializeField] private float radius = 1.6f;
    [SerializeField] private float life = 0.7f;
    [SerializeField] private float size = 0.11f;

    private float next;

    private void Update()
    {
        Color goal = VisualTheme.Instance.goal;
        if (glow != null)
        {
            float k = 0.5f + 0.5f * Mathf.Sin(Time.time * glowSpeed);
            glow.color = new Color(goal.r, goal.g, goal.b, Mathf.Lerp(glowAlpha.x, glowAlpha.y, k));
        }

        if (Time.time >= next)
        {
            next = Time.time + interval;
            Effects.Converge(transform.position, goal, perBurst, radius, life, size);
        }
    }
}
