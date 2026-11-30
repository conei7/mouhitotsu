using TMPro;
using UnityEngine;

/// <summary>
/// マップ部屋の扉。前に立って S か ↓ を押すと、その面に入る。
/// ジャンプのキーとは分けてある。扉のそばで跳びたい場面が多く、同じキーだと跳べなくなる。
/// どの面の扉かは、マップを読み込むときに並び順で割り当てる。
/// 別のワールドのマップ部屋へつながる扉にもなる（マップの N と P）。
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

    private const float LabelDistance = 0.95f;
    private const float CornerLabelDistance = 1.35f;
    private const float PromptAboveLabel = 0.65f;

    private StageData stage;
    private int linkWorld;      // 別のワールドへの扉なら、行き先のワールド（1から）。面の扉なら 0

    /// <summary>マップの N（次のワールド）なら +1、P（前のワールド）なら -1、面の扉なら 0</summary>
    public int LinkDelta { get; set; }
    private bool playerInside;
    private Transform visitor;      // 中にいるプレイヤー
    private bool entering;
    private Vector2 labelDirection = Vector2.up;
    private float labelDistance = LabelDistance;

    /// <summary>プレイヤーが前に立っている扉。無ければ null</summary>
    public static StageDoor Active { get; private set; }

    public int StageNumber => stage != null ? stage.stageNumber : 0;

    /// <summary>
    /// どの面の扉かを決める
    /// </summary>
    public void Setup(StageData stageData, bool cleared)
    {
        stage = stageData;
        if (label != null) label.text = stageData.name;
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

        if (Input.GetKeyDown(KeyCode.S) || Input.GetKeyDown(KeyCode.DownArrow) || Input.GetKeyDown(KeyCode.Return))
        {
            Enter();
        }
    }

    /// <summary>
    /// この扉の面に入る
    /// </summary>
    public void Enter()
    {
        if (entering || (stage == null && linkWorld == 0)) return;
        entering = true;
        AudioManager.Instance?.PlayDoor();
        Effects.Pop(transform, 0.25f, 0.2f);
        if (linkWorld > 0) StageManager.GoToHub(linkWorld);
        else StageManager.GoToStage(stage);
    }

    private void LateUpdate()
    {
        // 文字は壁のない側へ出し、画面に対してまっすぐに保つ。「Space」は面の名前のすぐ上に重ねて置く
        Camera cam = Camera.main;
        float angle = cam != null ? cam.transform.eulerAngles.z : 0f;
        Quaternion facing = Quaternion.Euler(0f, 0f, angle);
        Vector3 labelPosition = transform.position + (Vector3)(labelDirection * labelDistance);

        if (upright != null) upright.rotation = facing;
        if (label != null)
        {
            label.transform.position = labelPosition;
            label.transform.rotation = facing;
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
        if (prompt != null) prompt.SetActive(chosen);

        if (frame != null)
        {
            VisualTheme theme = VisualTheme.Instance;
            bool cleared = clearMark != null && clearMark.activeSelf;
            Color color = cleared ? theme.goal : theme.standableEdge;
            color.a = chosen ? 1f : 0.6f;
            frame.color = color;
        }
    }
}
