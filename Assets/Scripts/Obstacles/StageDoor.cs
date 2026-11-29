using TMPro;
using UnityEngine;

/// <summary>
/// マップ部屋の扉。前に立ってジャンプのキーを押すと、その面に入る。
/// どの面の扉かは、マップを読み込むときに並び順で割り当てる。
/// </summary>
public class StageDoor : MonoBehaviour
{
    [SerializeField] private SpriteRenderer frame;
    [SerializeField] private TextMeshPro label;
    [Tooltip("クリア済みの印")]
    [SerializeField] private GameObject clearMark;
    [Tooltip("前に立ったときに出す「Space」の表示")]
    [SerializeField] private GameObject prompt;
    [Tooltip("画面に対してまっすぐに保つもの（文字など）の親")]
    [SerializeField] private Transform upright;

    private StageData stage;
    private bool playerInside;
    private bool entering;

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

    private void Awake()
    {
        if (prompt != null) prompt.SetActive(false);
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (other.GetComponent<CharacterBase>() == null) return;
        playerInside = true;
        Active = this;
        Refresh();
    }

    private void OnTriggerExit2D(Collider2D other)
    {
        if (other.GetComponent<CharacterBase>() == null) return;
        playerInside = false;
        if (Active == this) Active = null;
        Refresh();
    }

    private void OnDisable()
    {
        if (Active == this) Active = null;
    }

    private void Update()
    {
        if (!playerInside || entering || stage == null || Time.timeScale == 0f) return;

        if (Input.GetKeyDown(KeyCode.Space) || Input.GetKeyDown(KeyCode.W) || Input.GetKeyDown(KeyCode.UpArrow)
            || Input.GetKeyDown(KeyCode.Return))
        {
            Enter();
        }
    }

    /// <summary>
    /// この扉の面に入る
    /// </summary>
    public void Enter()
    {
        if (entering || stage == null) return;
        entering = true;
        AudioManager.Instance?.PlaySwitch();
        Effects.Pop(transform, 0.25f, 0.2f);
        StageManager.GoToStage(stage);
    }

    private void LateUpdate()
    {
        // 文字は画面に対してまっすぐに保つ
        if (upright == null) return;
        Camera cam = Camera.main;
        float angle = cam != null ? cam.transform.eulerAngles.z : 0f;
        upright.rotation = Quaternion.Euler(0f, 0f, angle);
    }

    private void Refresh()
    {
        if (prompt != null) prompt.SetActive(playerInside);

        if (frame != null)
        {
            VisualTheme theme = VisualTheme.Instance;
            bool cleared = clearMark != null && clearMark.activeSelf;
            Color color = cleared ? theme.goal : theme.standableEdge;
            color.a = playerInside ? 1f : 0.6f;
            frame.color = color;
        }
    }
}
