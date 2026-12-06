using System.Collections;
using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// マップ部屋の関所（マップの =）。そのワールドの面を半分クリアするまで道をふさぐ壁。
/// 1つのマップ部屋の = はまとめて1つの関所になり、いっしょに消える
/// </summary>
public class WorldGate : MonoBehaviour
{
    [Tooltip("色を明るくしたり暗くしたりする幅。閉じているときに、ふつうの壁と見分けられるようにする")]
    [SerializeField] private float pulseAmount = 0.18f;
    [Tooltip("明るさが1往復する秒数")]
    [SerializeField] private float pulsePeriod = 1.6f;
    [Tooltip("消えるとき、真ん中から外へ順に消す間隔（秒/マス）")]
    [SerializeField] private float vanishStep = 0.06f;
    [Tooltip("1マスが縮んで消えるまでの秒数")]
    [SerializeField] private float vanishTime = 0.3f;

    private readonly List<SpriteRenderer> cells = new List<SpriteRenderer>();
    private Color baseColor;
    private bool opening;

    /// <summary>
    /// 関所の真ん中（ワールド座標）。カメラを寄せる先
    /// </summary>
    public Vector2 Center
    {
        get
        {
            if (cells.Count == 0) return transform.position;
            Vector2 sum = Vector2.zero;
            foreach (SpriteRenderer cell in cells) sum += (Vector2)cell.transform.position;
            return sum / cells.Count;
        }
    }

    /// <summary>
    /// 関所の広がり（マス）。カメラをどこまで引くかに使う
    /// </summary>
    public Vector2 Extent
    {
        get
        {
            if (cells.Count == 0) return Vector2.one;
            Vector2 min = cells[0].transform.position, max = min;
            foreach (SpriteRenderer cell in cells)
            {
                min = Vector2.Min(min, cell.transform.position);
                max = Vector2.Max(max, cell.transform.position);
            }
            return max - min + Vector2.one;
        }
    }

    /// <summary>
    /// 子に置いた壁のマスを集めて、関所の色にする
    /// </summary>
    public void Initialize()
    {
        baseColor = VisualTheme.Instance.gate;
        cells.Clear();
        foreach (SpriteRenderer r in GetComponentsInChildren<SpriteRenderer>())
        {
            cells.Add(r);
            r.color = baseColor;
        }
    }

    private void Update()
    {
        if (opening) return;
        float k = 1f + pulseAmount * Mathf.Sin(Time.time * Mathf.PI * 2f / Mathf.Max(0.1f, pulsePeriod));
        Color c = new Color(baseColor.r * k, baseColor.g * k, baseColor.b * k, baseColor.a);
        foreach (SpriteRenderer cell in cells) if (cell != null) cell.color = c;
    }

    /// <summary>
    /// 演出なしで消す。前に開けてあった関所
    /// </summary>
    public void RemoveNow()
    {
        Destroy(gameObject);
    }

    /// <summary>
    /// 真ん中から外へ順に砕いて消す。当たり判定は初めに消す
    /// </summary>
    public void Open()
    {
        if (opening) return;
        opening = true;
        var composite = GetComponent<CompositeCollider2D>();
        if (composite != null) composite.enabled = false;
        foreach (Collider2D c in GetComponentsInChildren<Collider2D>()) c.enabled = false;
        StartCoroutine(OpenRoutine());
    }

    private IEnumerator OpenRoutine()
    {
        Vector2 center = Center;
        Color edge = VisualTheme.Instance.standableEdge;
        cells.Sort((a, b) => Vector2.Distance(a.transform.position, center)
            .CompareTo(Vector2.Distance(b.transform.position, center)));

        AudioManager.Instance?.PlayDoor();
        GravityCamera.Shake(0.15f, 0.3f);
        Effects.Ring(center, edge, 16, 7f, 0.5f, 0.2f);

        float startDistance = cells.Count > 0 ? Vector2.Distance(cells[0].transform.position, center) : 0f;
        int index = 0;
        float elapsed = 0f;
        while (index < cells.Count)
        {
            elapsed += Time.deltaTime;
            while (index < cells.Count
                && (Vector2.Distance(cells[index].transform.position, center) - startDistance) * vanishStep <= elapsed)
            {
                SpriteRenderer cell = cells[index++];
                Effects.Burst(cell.transform.position, baseColor, 5, 4f, 0.45f, 0.18f);
                StartCoroutine(Shrink(cell));
            }
            yield return null;
        }
        yield return new WaitForSeconds(vanishTime);
        Destroy(gameObject);
    }

    private IEnumerator Shrink(SpriteRenderer cell)
    {
        Transform t = cell.transform;
        Vector3 from = t.localScale;
        Color start = cell.color;
        for (float time = 0f; time < vanishTime; time += Time.deltaTime)
        {
            float k = 1f - time / vanishTime;
            t.localScale = from * k;
            cell.color = new Color(start.r, start.g, start.b, start.a * k);
            yield return null;
        }
        cell.enabled = false;
    }
}
