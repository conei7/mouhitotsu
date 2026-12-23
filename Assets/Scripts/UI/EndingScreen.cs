using System.Collections;
using TMPro;
using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// 終わりの場面。本体の最後の面をクリアすると、マップ部屋へ戻る前に1度通る。
/// 下向きの重力で落ちてきた顔に、上向きがもう1本足されて浮く。その後に題と遊んだ記録を出す。言葉は出さない。
/// 途中で押すと終わりまで飛ばし、出そろってから押すとマップ部屋へ戻る。
/// 場面は Editor のメニュー「Mouhitotsu/終わりの場面を作る」で組む
/// </summary>
public class EndingScreen : MonoBehaviour
{
    [Header("顔と重力")]
    [SerializeField] private Image face;
    [SerializeField] private RectTransform floor;
    [SerializeField] private Image downArrow;
    [SerializeField] private Image upArrow;
    [Tooltip("上向きが足されたときに広がる粒")]
    [SerializeField] private Image[] sparks = new Image[0];

    [Header("題と記録")]
    [SerializeField] private TMP_Text title;
    [Tooltip("題のうち、++ の前までの文字の数")]
    [SerializeField] private int titleBaseLength = 9;
    [SerializeField] private CanvasGroup[] statCells = new CanvasGroup[0];
    [SerializeField] private TMP_Text clears;
    [SerializeField] private TMP_Text stars;
    [SerializeField] private TMP_Text jumps;
    [SerializeField] private TMP_Text switches;
    [SerializeField] private TMP_Text deaths;
    [SerializeField] private TMP_Text time;
    [Tooltip("出そろったら出す、先へ進む印")]
    [SerializeField] private CanvasGroup next;

    [Header("動き（Canvas の単位と秒）")]
    [SerializeField] private float startHeight = 760f;
    [SerializeField] private float fallGravity = 2600f;
    [SerializeField] private float landSquash = 0.3f;
    [Tooltip("浮いて止まる高さ（床に立っているときから）")]
    [SerializeField] private float floatHeight = 120f;
    [SerializeField] private float floatTime = 1.6f;
    [SerializeField] private float bobAmount = 12f;
    [SerializeField] private float bobPeriod = 3.4f;
    [SerializeField] private float turnSpeed = 14f;
    [Tooltip("記録を1つ出す間隔")]
    [SerializeField] private float statStep = 0.22f;
    [Tooltip("数が0から上がりきるまで")]
    [SerializeField] private float countTime = 0.7f;
    [SerializeField] private float sparkDistance = 210f;

    private PlayerSkins skins;
    private PlayerSkins.Skin skin;
    private Vector2 rest;           // 床に立っているときの顔の場所
    private bool floating;
    private float floatClock;
    private float squash;
    private bool complete;
    private bool leaving;
    private float shownAt;
    private Coroutine routine;

    private int clearCount, clearTotal, starCount, starTotal, jumpCount, switchCount, deathCount, seconds;

    private void Start()
    {
        skins = PlayerSkins.Instance;
        if (skins != null && skins.Count > 0)
        {
            skin = skins.Get(skins.Selected);
            if (skin != null && skin.sprite != null) face.sprite = skin.sprite;
        }
        face.color = PlayerSkins.CurrentColor();

        PlayerStats.CountClears(out clearCount, out clearTotal);
        starCount = PlayerSkins.CollectedStars();
        starTotal = PlayerStats.StarStages();
        jumpCount = PlayerStats.Get(PlayerStats.Kind.Jumps);
        switchCount = PlayerStats.Get(PlayerStats.Kind.Switches);
        deathCount = PlayerStats.Get(PlayerStats.Kind.Deaths);
        seconds = PlayerStats.Get(PlayerStats.Kind.Seconds);

        rest = face.rectTransform.anchoredPosition;
        face.rectTransform.anchoredPosition = new Vector2(rest.x, startHeight);
        SetAlpha(downArrow, 0f);
        SetAlpha(upArrow, 0f);
        foreach (Image spark in sparks) SetAlpha(spark, 0f);
        foreach (CanvasGroup cell in statCells) cell.alpha = 0f;
        next.alpha = 0f;
        title.maxVisibleCharacters = 0;
        SetCounts(0f);
        shownAt = Time.unscaledTime;
        routine = StartCoroutine(Play());
    }

    private IEnumerator Play()
    {
        while (SceneFlow.IsBusy) yield return null;
        yield return Wait(0.35f);

        // いつもの重力。落ちて着く
        yield return Fade(downArrow, 0.25f);
        float speed = 0f;
        RectTransform f = face.rectTransform;
        while (f.anchoredPosition.y > rest.y)
        {
            speed += fallGravity * Time.unscaledDeltaTime;
            f.anchoredPosition = new Vector2(rest.x, Mathf.Max(rest.y, f.anchoredPosition.y - speed * Time.unscaledDeltaTime));
            yield return null;
        }
        squash = landSquash;
        AudioManager.Instance?.PlayLand();
        yield return Wait(0.45f);

        // 題は1字ずつ
        for (int i = 1; i <= titleBaseLength; i++)
        {
            title.maxVisibleCharacters = i;
            yield return Wait(0.05f);
        }
        yield return Wait(0.55f);

        // もう1本。++ と一緒に上向きが足される
        AddUp();
        title.maxVisibleCharacters = titleBaseLength + 1;
        yield return Wait(0.22f);
        title.maxVisibleCharacters = titleBaseLength + 2;
        AudioManager.Instance?.PlaySwitch(true);
        yield return Wait(floatTime);

        // 遊んだ記録
        for (int i = 0; i < statCells.Length; i++)
        {
            StartCoroutine(ShowCell(statCells[i]));
            yield return Wait(statStep);
        }
        for (float t = 0f; t < countTime; t += Time.unscaledDeltaTime)
        {
            float k = 1f - Mathf.Pow(1f - t / countTime, 3f);
            SetCounts(k);
            yield return null;
        }
        Finish();
    }

    private void AddUp()
    {
        SetAlpha(upArrow, 1f);
        Effects.Pop(upArrow.transform, 0.5f, 0.3f);
        AudioManager.Instance?.PlaySwitch(true);
        floating = true;
        StartCoroutine(Sparks());
    }

    /// <summary>出そろった姿にする。飛ばしたときもここへ来る</summary>
    private void Finish()
    {
        if (complete) return;
        complete = true;
        if (routine != null) StopCoroutine(routine);
        SetAlpha(downArrow, 1f);
        SetAlpha(upArrow, 1f);
        if (!floating)
        {
            face.rectTransform.anchoredPosition = rest;
            floating = true;
        }
        title.maxVisibleCharacters = int.MaxValue;
        foreach (CanvasGroup cell in statCells) cell.alpha = 1f;
        SetCounts(1f);
        AudioManager.Instance?.PlayGoal();
        shownAt = Time.unscaledTime;
    }

    private void Update()
    {
        if (skin != null && skin.rainbow) face.color = skins.ColorOf(skin, Time.unscaledTime);
        UpdateFace();
        if (complete) next.alpha = 0.55f + 0.45f * Mathf.Sin((Time.unscaledTime - shownAt) * 3f);
        if (GameInput.JumpDown || GameInput.DoorDown) Press();
    }

    private void UpdateFace()
    {
        RectTransform f = face.rectTransform;
        float dt = Time.unscaledDeltaTime;
        if (floating)
        {
            floatClock += dt;
            float k = Mathf.SmoothStep(0f, 1f, Mathf.Clamp01(floatClock / floatTime));
            float bob = Mathf.Sin(floatClock * Mathf.PI * 2f / bobPeriod) * bobAmount * k;
            f.anchoredPosition = rest + new Vector2(0f, floatHeight * k + bob);
            f.localRotation = Quaternion.Euler(0f, 0f, Mathf.Sin(floatClock * Mathf.Deg2Rad * turnSpeed * 4f) * turnSpeed * k);
            if (floor != null) floor.localScale = new Vector3(1f - k, 1f, 1f);
        }
        squash = Mathf.Lerp(squash, 0f, 1f - Mathf.Exp(-10f * dt));
        f.localScale = new Vector3(1f + squash, 1f - squash, 1f);
    }

    /// <summary>画面のどこかを押した。Canvas の全体を覆うボタンからも呼ばれる</summary>
    public void Press()
    {
        if (leaving || SceneFlow.IsBusy) return;
        if (!complete)
        {
            Finish();
            return;
        }
        // 飛ばした勢いの連打で、記録を見る前に出ないようにする
        if (Time.unscaledTime - shownAt < 0.4f) return;
        leaving = true;
        AudioManager.Instance?.PlaySelect();
        StageManager.GoToHub();
    }

    private void SetCounts(float k)
    {
        clears.text = $"{Part(clearCount, k)}/{clearTotal}";
        stars.text = $"{Part(starCount, k)}/{starTotal}";
        jumps.text = Part(jumpCount, k).ToString();
        switches.text = Part(switchCount, k).ToString();
        deaths.text = Part(deathCount, k).ToString();
        time.text = PlayerStats.FormatTime(Part(seconds, k));
    }

    private static int Part(int value, float k) => Mathf.RoundToInt(value * Mathf.Clamp01(k));

    private IEnumerator ShowCell(CanvasGroup cell)
    {
        for (float t = 0f; t < 0.2f; t += Time.unscaledDeltaTime)
        {
            cell.alpha = t / 0.2f;
            yield return null;
        }
        cell.alpha = 1f;
    }

    private IEnumerator Sparks()
    {
        Vector2 from = face.rectTransform.anchoredPosition;
        Color color = VisualTheme.Instance.goal;
        const float life = 0.7f;
        for (float t = 0f; t < life; t += Time.unscaledDeltaTime)
        {
            float k = t / life;
            for (int i = 0; i < sparks.Length; i++)
            {
                float a = i * Mathf.PI * 2f / sparks.Length;
                var dir = new Vector2(Mathf.Cos(a), Mathf.Sin(a));
                sparks[i].rectTransform.anchoredPosition = from + dir * (sparkDistance * (1f - Mathf.Pow(1f - k, 3f)));
                sparks[i].color = new Color(color.r, color.g, color.b, 1f - k);
            }
            yield return null;
        }
        foreach (Image spark in sparks) SetAlpha(spark, 0f);
    }

    private static IEnumerator Fade(Graphic graphic, float seconds)
    {
        for (float t = 0f; t < seconds; t += Time.unscaledDeltaTime)
        {
            SetAlpha(graphic, t / seconds);
            yield return null;
        }
        SetAlpha(graphic, 1f);
    }

    private static IEnumerator Wait(float seconds)
    {
        for (float t = 0f; t < seconds; t += Time.unscaledDeltaTime) yield return null;
    }

    private static void SetAlpha(Graphic graphic, float alpha)
    {
        Color c = graphic.color;
        c.a = alpha;
        graphic.color = c;
    }
}
