using System.Collections;
using TMPro;
using UnityEngine;

/// <summary>
/// マップ部屋の扉。前に立って S か ↓ を押すと、その面に入る。
/// ジャンプのキーとは分けてある。扉のそばで跳びたい場面が多く、同じキーだと跳べなくなる。
/// どの面の扉かは、マップを読み込むときに並び順で割り当てる。
/// 別のワールドのマップ部屋へつながる扉にもなる（マップの N と P）。
/// 開いていない扉は暗く見せ、入れない。手前の面をクリアして戻ってくると開く。
/// </summary>
public class StageDoor : MonoBehaviour
{
    [SerializeField] private SpriteRenderer frame;
    [SerializeField] private TextMeshPro label;
    [Tooltip("クリア済みの印")]
    [SerializeField] private GameObject clearMark;
    [Tooltip("前に立ったときに出す、入るキーの表示")]
    [SerializeField] private GameObject prompt;
    [Tooltip("画面に対してまっすぐに保つもの（文字など）の親")]
    [SerializeField] private Transform upright;
    [Tooltip("扉の内側を塗る。閉じた扉は暗く、クリアした扉はゴールの色にする")]
    [SerializeField] private SpriteRenderer fill;
    [Tooltip("まだクリアしていない開いた扉の後ろで、ゆっくり明滅する光")]
    [SerializeField] private SpriteRenderer glow;

    private const float LabelDistance = 0.95f;
    private const float CornerLabelDistance = 1.35f;
    private const float PromptAboveLabel = 0.65f;
    private const float SideLabelGap = 0.6f;    // 壁の扉で、扉のまん中から文字の近いほうの端まで
    private const float MarkDelay = 0.4f;       // 部屋が明けてから印を付けるまで
    private const float LockedAlpha = 0.35f;
    private const float LabelHalfHeight = 0.25f;     // 文字の高さの半分（ふだんの大きさ）
    private const float MaxOverviewLabelScale = 3f;   // 全体図で文字を大きくする上限。大きすぎると隣の扉の文字と重なる

    private StageData stage;
    private int linkWorld;      // 別のワールドへの扉なら、行き先のワールド（1から）。面の扉なら 0

    /// <summary>マップの N（次のワールド）なら +1、P（前のワールド）なら -1、面の扉なら 0</summary>
    public int LinkDelta { get; set; }
    private bool playerInside;
    private Transform visitor;      // 中にいるプレイヤー
    private bool entering;
    private bool locked;
    private Color labelColor = Color.white;
    private Vector2 labelDirection = Vector2.up;
    private float labelDistance = LabelDistance;
    private Vector3 labelScale = Vector3.one;
    private int labelOrder;
    private const int OverviewLabelOrder = 40;   // 全体図では文字を仕掛けやプレイヤーより手前に出す。大きくした文字がスイッチに隠れる

    /// <summary>プレイヤーが前に立っている扉。無ければ null</summary>
    public static StageDoor Active { get; private set; }

    public int StageNumber => stage != null ? stage.stageNumber : 0;

    /// <summary>まだ開いていない扉か</summary>
    public bool Locked => locked;

    /// <summary>今、扉に入るボタンを押せば入れるか。携帯の扉のボタンを光らせるのに使う</summary>
    public static bool CanEnterNow => Active != null && Active.playerInside && !Active.locked && !Active.entering
        && (Active.stage != null || Active.linkWorld > 0);

    /// <summary>
    /// 扉を閉じる・開ける。演出なしで見た目だけ切り替える
    /// </summary>
    public void SetLocked(bool value)
    {
        locked = value;
        Refresh();
    }

    /// <summary>
    /// クリアして戻ってきた扉。初めてのクリアなら、少し待ってから印を付ける
    /// </summary>
    public void PlayCleared(bool firstTime)
    {
        if (!firstTime || clearMark == null)
        {
            Effects.Pop(transform, 0.15f, 0.2f);
            return;
        }
        clearMark.SetActive(false);
        Refresh();
        StartCoroutine(MarkRoutine());
    }

    /// <summary>
    /// いまのクリアで開いた扉。閉じた姿から始めて、印が付いた後に開く
    /// </summary>
    public void PlayUnlock(float delay)
    {
        locked = true;
        Refresh();
        StartCoroutine(UnlockRoutine(delay));
    }

    private IEnumerator MarkRoutine()
    {
        yield return new WaitForSeconds(MarkDelay);
        clearMark.SetActive(true);
        Refresh();
        AudioManager.Instance?.PlaySwitch(true);
        Effects.Pop(transform, 0.35f, 0.25f);
        Effects.Ring(transform.position, VisualTheme.Instance.goal, 10, 5f, 0.4f, 0.16f);
    }

    private IEnumerator UnlockRoutine(float delay)
    {
        yield return new WaitForSeconds(delay);
        locked = false;
        Refresh();
        AudioManager.Instance?.PlayDoor();
        Effects.Pop(transform, 0.4f, 0.3f);
        Effects.Ring(transform.position, VisualTheme.Instance.standableEdge, 10, 5f, 0.4f, 0.16f);
    }

    /// <summary>
    /// どの面の扉かを決める
    /// </summary>
    public void Setup(StageData stageData, bool cleared)
    {
        stage = stageData;
        if (label != null) label.text = (StageDatabase.Instance != null ? StageDatabase.Instance.GetStageCode(stageData) : stageData.name) + UiText.StarMark(stageData);
        if (clearMark != null) clearMark.SetActive(cleared);
        Refresh();
    }

    /// <summary>
    /// 別のワールドのマップ部屋へつながる扉にする
    /// </summary>
    public void SetupWorldLink(int world, string worldName)
    {
        stage = null;
        linkWorld = world;
        if (label != null) label.text = worldName;
        if (clearMark != null) clearMark.SetActive(false);
        Refresh();
    }

    /// <summary>
    /// 扉を面に付ける。baseDirection は扉の足元が向く先（床なら下、右の壁なら右）。
    /// openDirection は壁のない側。角の扉では斜めになり、文字をそちらへ出す
    /// </summary>
    public void AttachTo(Vector2 baseDirection, Vector2 openDirection)
    {
        float angle = Mathf.Atan2(baseDirection.x, -baseDirection.y) * Mathf.Rad2Deg;
        transform.rotation = Quaternion.Euler(0f, 0f, angle);

        if (openDirection.sqrMagnitude < 0.01f) openDirection = -baseDirection;
        // 床の扉は、横が壁でも文字を真上に出す。扉を隣り合わせに並べたとき、斜めに出すと隣の文字と重なる
        if (baseDirection.y < -0.5f) openDirection = Vector2.up;
        bool corner = Mathf.Abs(openDirection.x) > 0.01f && Mathf.Abs(openDirection.y) > 0.01f;
        labelDirection = openDirection.normalized;
        labelDistance = corner ? CornerLabelDistance : LabelDistance;
    }

    private void Awake()
    {
        if (prompt != null) prompt.SetActive(false);
        if (label != null) { labelColor = label.color; labelScale = label.transform.localScale; labelOrder = label.sortingOrder; }
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (other.GetComponent<CharacterBase>() == null) return;
        playerInside = true;
        visitor = other.transform;
        if (Active == null || !Active.playerInside) Choose(this);
        Refresh();
    }

    private void OnTriggerExit2D(Collider2D other)
    {
        if (other.GetComponent<CharacterBase>() == null) return;
        playerInside = false;
        visitor = null;
        if (Active == this) Choose(null);
        Refresh();
    }

    private void OnDisable()
    {
        if (Active == this) Active = null;
    }

    private void Update()
    {
        if (!playerInside) return;

        // 扉は隣り合わせに並ぶことがある。2つに同時に触れているときは、近いほうだけが反応する
        if (Active != this && (Active == null || !Active.playerInside || DistanceTo(visitor) < Active.DistanceTo(visitor))) Choose(this);

        if (Active != this || entering || (stage == null && linkWorld == 0) || Time.timeScale == 0f) return;

        if (GameInput.DoorDown)
        {
            // 閉じた扉は、小さく揺れるだけで入れない
            if (locked) Effects.Pop(transform, 0.08f, 0.12f);
            else Enter();
        }
    }

    /// <summary>
    /// この扉の面に入る
    /// </summary>
    public void Enter()
    {
        if (entering || locked || (stage == null && linkWorld == 0)) return;
        // 場面が切り替わりきる前は、次の切り替えが無視される。入ったことにすると、この扉に二度と入れなくなる（2026-12-28）
        if (SceneFlow.IsBusy) return;
        entering = true;
        AudioManager.Instance?.PlayDoor();
        Effects.Pop(transform, 0.25f, 0.2f);
        if (linkWorld > 0) StageManager.GoToHub(linkWorld);
        else StageManager.GoToStage(stage);
    }

    private void LateUpdate()
    {
        // まだクリアしていない開いた扉は、後ろの光で次に入る扉だと見せる（2026-12-22）
        if (glow != null)
        {
            bool beckon = !locked && stage != null && (clearMark == null || !clearMark.activeSelf);
            float k = 0.5f + 0.5f * Mathf.Sin(Time.time * 2.4f + transform.position.x * 0.7f);
            Color c = VisualTheme.Instance.standableEdge;
            c.a = beckon ? Mathf.Lerp(0.06f, 0.2f, k) : 0f;
            glow.color = c;
        }

        // 文字は壁のない側へ出し、画面に対してまっすぐに保つ。「Space」は面の名前のすぐ上に重ねて置く
        Camera cam = Camera.main;
        float angle = cam != null ? cam.transform.eulerAngles.z : 0f;
        Quaternion facing = Quaternion.Euler(0f, 0f, angle);
        // 広い部屋の全体図では、引いたぶんだけ文字を大きくする。そのままだと番号が点にしか見えない
        float zoom = Mathf.Min(GravityCamera.ZoomOut, MaxOverviewLabelScale);
        // 壁の扉は文字を横へ出す。長い名前でも扉に重ならないよう、文字の幅の半分だけ遠ざける
        float distance = labelDistance + (zoom - 1f) * LabelHalfHeight;   // 大きくした分だけ扉から離す。離しすぎると隣の仕掛けに重なる
        bool sideways = Mathf.Abs(labelDirection.x) > 0.9f;
        if (sideways && label != null) distance = SideLabelGap + label.preferredWidth * 0.5f * zoom;
        Vector3 labelPosition = transform.position + (Vector3)(labelDirection * distance);

        if (upright != null) upright.rotation = facing;
        if (label != null)
        {
            label.transform.position = labelPosition;
            label.transform.rotation = facing;
            label.transform.localScale = labelScale * zoom;
            label.sortingOrder = zoom > 1.01f ? OverviewLabelOrder : labelOrder;
        }
        if (prompt != null)
        {
            prompt.transform.position = labelPosition + facing * Vector3.up * PromptAboveLabel;
            prompt.transform.rotation = facing;
        }
    }

    private float DistanceTo(Transform target)
    {
        if (target == null) return float.MaxValue;
        return ((Vector2)(target.position - transform.position)).sqrMagnitude;
    }

    private static void Choose(StageDoor door)
    {
        StageDoor previous = Active;
        Active = door;
        if (previous != null && previous != door) previous.Refresh();
        if (door != null) door.Refresh();
    }

    private void Refresh()
    {
        bool chosen = playerInside && Active == this;
        if (prompt != null) prompt.SetActive(chosen && !locked && !GameInput.TouchMode);

        if (label != null)
        {
            Color text = labelColor;
            if (locked) text.a *= LockedAlpha;
            label.color = text;
        }

        if (frame != null)
        {
            VisualTheme theme = VisualTheme.Instance;
            bool cleared = clearMark != null && clearMark.activeSelf;
            Color color = locked ? theme.switchOff : cleared ? theme.goal : theme.standableEdge;
            color.a = locked ? LockedAlpha + 0.2f : chosen ? 1f : 0.6f;
            frame.color = color;
        }

        if (fill != null)
        {
            VisualTheme theme = VisualTheme.Instance;
            bool cleared = clearMark != null && clearMark.activeSelf;
            Color inside = locked ? new Color(0f, 0f, 0f, 0.45f)
                : cleared ? new Color(theme.goal.r, theme.goal.g, theme.goal.b, 0.3f)
                : new Color(theme.standableEdge.r, theme.standableEdge.g, theme.standableEdge.b, 0.12f);
            if (chosen && !locked) inside.a += 0.18f;
            fill.color = inside;
        }
    }
}
