using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 面の空気を作る。奥で漂う粒・画面の端の暗がり・一瞬の光・重力が変わったときに流れる線。
/// 面を読み込むたびに RuntimeMapLoader が Resources/Atmosphere から置く。部品は「Mouhitotsu/演出の部品を作る」が組む。
/// 粒の数は面の広さで変わるので、プレハブの中の見本を写して使う
/// </summary>
[DefaultExecutionOrder(1000)]   // カメラが動いた後に、暗がりと光をカメラへ合わせる
public class Atmosphere : MonoBehaviour
{
    [Header("部品")]
    [SerializeField] private SpriteRenderer moteTemplate;
    [SerializeField] private SpriteRenderer streakTemplate;
    [SerializeField] private SpriteRenderer vignette;
    [SerializeField] private SpriteRenderer flash;

    [Header("漂う粒")]
    [Tooltip("100マスあたりの粒の数")]
    [SerializeField] private float motesPer100Cells = 9f;
    [SerializeField] private int maxMotes = 70;
    [Tooltip("部屋の外へ広げる幅（マス）")]
    [SerializeField] private float margin = 8f;
    [SerializeField] private Vector2 moteSize = new Vector2(0.08f, 0.26f);
    [SerializeField] private Vector2 moteAlpha = new Vector2(0.07f, 0.3f);
    [SerializeField] private Vector2 moteSpeed = new Vector2(0.08f, 0.3f);
    [Tooltip("カメラが動いたとき、粒がどれだけ遅れて動くか。0 で止まり、1 でカメラと一緒に動く")]
    [SerializeField] private Vector2 moteParallax = new Vector2(0.15f, 0.55f);

    [Header("端の暗がり")]
    [Range(0f, 1f)] [SerializeField] private float vignetteAlpha = 0.55f;

    [Header("重力が変わったときの線")]
    [SerializeField] private int streakCount = 16;
    [SerializeField] private float streakSpeed = 30f;
    [SerializeField] private float streakLife = 0.32f;
    [SerializeField] private Vector2 streakLength = new Vector2(0.8f, 2.2f);
    [SerializeField] private float streakWidth = 0.07f;
    [Range(0f, 1f)] [SerializeField] private float streakAlpha = 0.45f;

    private class Mote
    {
        public SpriteRenderer renderer;
        public Vector2 home;
        public Vector2 velocity;
        public float parallax;
        public float alpha;
        public float phase;
        public float twinkle;
    }

    private class Streak
    {
        public SpriteRenderer renderer;
        public Vector2 position;
        public Vector2 velocity;
        public float life;
        public float maxLife;
        public bool active;
    }

    private static Atmosphere current;

    private readonly List<Mote> motes = new List<Mote>();
    private readonly List<Streak> streaks = new List<Streak>();
    private Rect area;
    private Camera cam;
    private Vector3 camStart;
    private Color flashColor;
    private float flashAlpha;
    private float flashTime;
    private float flashLeft;

    private void Awake()
    {
        current = this;
        if (moteTemplate != null) moteTemplate.gameObject.SetActive(false);
        if (streakTemplate != null) streakTemplate.gameObject.SetActive(false);
        if (flash != null) flash.color = Color.clear;
    }

    private void OnDestroy()
    {
        if (current == this) current = null;
    }

    /// <summary>
    /// 部屋の大きさを渡して粒をまく。tint は粒の色（ワールドの壁の色を明るくしたもの）
    /// </summary>
    public void Init(Rect room, Color tint)
    {
        cam = Camera.main;
        camStart = cam != null ? cam.transform.position : Vector3.zero;
        area = new Rect(room.xMin - margin, room.yMin - margin, room.width + margin * 2f, room.height + margin * 2f);
        if (moteTemplate == null) return;

        int count = Mathf.Min(maxMotes, Mathf.RoundToInt(area.width * area.height / 100f * motesPer100Cells));
        for (int i = 0; i < count; i++)
        {
            SpriteRenderer r = Instantiate(moteTemplate, transform);
            r.gameObject.SetActive(true);
            float size = Random.Range(moteSize.x, moteSize.y);
            r.transform.localScale = Vector3.one * size;
            // 大きい粒ほど手前に見せる。手前の粒はカメラから遅れにくく、濃い
            float near = Mathf.InverseLerp(moteSize.x, moteSize.y, size);
            var m = new Mote
            {
                renderer = r,
                home = new Vector2(Random.Range(area.xMin, area.xMax), Random.Range(area.yMin, area.yMax)),
                velocity = Random.insideUnitCircle.normalized * Random.Range(moteSpeed.x, moteSpeed.y),
                parallax = Mathf.Lerp(moteParallax.y, moteParallax.x, near),
                alpha = Mathf.Lerp(moteAlpha.x, moteAlpha.y, near * 0.6f + Random.value * 0.4f),
                phase = Random.Range(0f, Mathf.PI * 2f),
                twinkle = Random.Range(0.6f, 1.6f),
            };
            r.color = new Color(tint.r, tint.g, tint.b, 0f);
            motes.Add(m);
        }
    }

    /// <summary>画面を一瞬その色で光らせる。やられたときやクリアしたときに使う</summary>
    public static void Flash(Color color, float alpha, float time)
    {
        if (current == null || current.flash == null) return;
        current.flashColor = color;
        current.flashAlpha = alpha;
        current.flashTime = Mathf.Max(0.01f, time);
        current.flashLeft = current.flashTime;
    }

    /// <summary>重力が変わった向きへ、画面を横切る線を流す。重力が無いときは何もしない</summary>
    public static void GravityShift(Vector2 gravity)
    {
        if (current == null || gravity.sqrMagnitude < 0.01f) return;
        current.SpawnStreaks(gravity.normalized);
    }

    private void SpawnStreaks(Vector2 dir)
    {
        if (streakTemplate == null || cam == null) return;
        float halfH = cam.orthographicSize;
        float halfW = halfH * cam.aspect;
        Vector2 center = cam.transform.position;
        float reach = Mathf.Sqrt(halfW * halfW + halfH * halfH);
        Vector2 side = new Vector2(-dir.y, dir.x);
        float angle = Mathf.Atan2(dir.y, dir.x) * Mathf.Rad2Deg;

        for (int i = 0; i < streakCount; i++)
        {
            Streak s = GetStreak();
            float across = Random.Range(-reach, reach);
            float along = Random.Range(-reach, reach * 0.3f);
            s.position = center + side * across + dir * along;
            s.velocity = dir * streakSpeed * Random.Range(0.7f, 1.2f);
            s.maxLife = streakLife * Random.Range(0.7f, 1f);
            s.life = s.maxLife;
            s.active = true;
            s.renderer.transform.rotation = Quaternion.Euler(0f, 0f, angle);
            s.renderer.transform.localScale = new Vector3(Random.Range(streakLength.x, streakLength.y), streakWidth, 1f);
            s.renderer.gameObject.SetActive(true);
        }
    }

    private Streak GetStreak()
    {
        foreach (Streak s in streaks)
        {
            if (!s.active) return s;
        }
        var made = new Streak { renderer = Instantiate(streakTemplate, transform) };
        streaks.Add(made);
        return made;
    }

    private void LateUpdate()
    {
        if (cam == null) cam = Camera.main;
        float t = Time.time;
        float dt = Time.deltaTime;
        Vector2 camMove = cam != null ? (Vector2)(cam.transform.position - camStart) : Vector2.zero;

        foreach (Mote m in motes)
        {
            m.home += (m.velocity + new Vector2(Mathf.Sin(t * 0.7f + m.phase), Mathf.Cos(t * 0.5f + m.phase)) * 0.05f) * dt;
            if (m.home.x < area.xMin) m.home.x += area.width;
            else if (m.home.x > area.xMax) m.home.x -= area.width;
            if (m.home.y < area.yMin) m.home.y += area.height;
            else if (m.home.y > area.yMax) m.home.y -= area.height;

            m.renderer.transform.position = m.home + camMove * m.parallax;
            Color c = m.renderer.color;
            c.a = m.alpha * (0.65f + 0.35f * Mathf.Sin(t * m.twinkle + m.phase));
            m.renderer.color = c;
        }

        foreach (Streak s in streaks)
        {
            if (!s.active) continue;
            s.life -= dt;
            if (s.life <= 0f)
            {
                s.active = false;
                s.renderer.gameObject.SetActive(false);
                continue;
            }
            s.position += s.velocity * dt;
            s.renderer.transform.position = s.position;
            float k = s.life / s.maxLife;
            s.renderer.color = new Color(1f, 1f, 1f, streakAlpha * k * Mathf.Min(1f, (1f - k) * 6f));
        }

        FitToCamera(vignette);
        if (vignette != null) vignette.color = new Color(0f, 0f, 0f, vignetteAlpha);

        FitToCamera(flash);
        if (flash != null)
        {
            // 光は止まっている間（ヒットストップ）も消えていくよう、実時間で減らす
            if (flashLeft > 0f) flashLeft -= Time.unscaledDeltaTime;
            float k = Mathf.Clamp01(flashLeft / Mathf.Max(0.01f, flashTime));
            flash.color = new Color(flashColor.r, flashColor.g, flashColor.b, flashAlpha * k * k);
        }
    }

    /// <summary>カメラの見える範囲をちょうど覆う。カメラが傾いても一緒に傾ける</summary>
    private void FitToCamera(SpriteRenderer r)
    {
        if (r == null || cam == null) return;
        Transform ct = cam.transform;
        r.transform.SetPositionAndRotation(new Vector3(ct.position.x, ct.position.y, 0f), ct.rotation);
        float h = cam.orthographicSize * 2f;
        r.transform.localScale = new Vector3(h * cam.aspect * 1.04f, h * 1.04f, 1f);
    }
}
