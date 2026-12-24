using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 今ジャンプしたらどこへ飛ぶかを点線で見せる。
/// 空中操作がないので、跳ぶ前に着地点を読めるようにする。
/// LineRenderer と着地マーカーはプレハブ側に置き、ここでは位置だけを更新する。
/// 途中でトゲや落下に当たるときは、線をそこで切って赤くする（VisualTheme.trajectoryDanger）。降りる所がトゲにおおわれた面のときも赤くする。
/// 重力スイッチに触れるときは、そこで線を切る。触れた先は重力が変わって別の線になる（2026-12-24）。
/// 線の先の壁を変えるボタンとゴールも同じ。
/// </summary>
[RequireComponent(typeof(LineRenderer))]
public class TrajectoryPreview : MonoBehaviour
{
    [SerializeField] private CharacterBase character;
    [Tooltip("着地点に置くマーカー（任意）")]
    [SerializeField] private Transform landingMarker;
    [Tooltip("何ステップ先まで計算するか")]
    [SerializeField] private int maxSteps = 150;
    [Tooltip("何ステップごとに点を打つか")]
    [SerializeField] private int stride = 2;
    [Tooltip("立ち止まっている間だけ、向いている側へ跳んだときの線を出す。歩き出す前に着地点を読めるようにする")]
    [SerializeField] private bool facingWhenIdle;

    private LineRenderer line;
    private readonly List<Vector2> points = new List<Vector2>();
    private Vector3[] buffer = new Vector3[0];
    private float stillTime;

    // トゲ・落下・スイッチはトリガーなので、トリガーも拾う
    private static readonly Collider2D[] touchHits = new Collider2D[16];
    private readonly List<Collider2D> touchedAtStart = new List<Collider2D>();
    private ContactFilter2D touchFilter;

    private enum PathEnd { Clear, Danger, Changes }
    private Color safeStart, safeEnd;
    private bool showingDanger;
    private SpriteRenderer markerRenderer;
    private float markerAlpha;

    private void Awake()
    {
        line = GetComponent<LineRenderer>();
        line.useWorldSpace = true;
        if (character == null) character = GetComponentInParent<CharacterBase>();
        safeStart = line.startColor;
        safeEnd = line.endColor;
        touchFilter = new ContactFilter2D();
        touchFilter.NoFilter();
        touchFilter.useTriggers = true;
        if (landingMarker != null) markerRenderer = landingMarker.GetComponent<SpriteRenderer>();
        if (markerRenderer != null) markerAlpha = markerRenderer.color.a;
    }

    /// <summary>着地点の影をスキンの形にする</summary>
    public void SetMarkerSprite(Sprite sprite)
    {
        if (markerRenderer != null && sprite != null) markerRenderer.sprite = sprite;
    }

    /// <summary>着地点の影をスキンの色にする。薄さは元のまま</summary>
    public void SetMarkerColor(Color color)
    {
        if (markerRenderer != null) markerRenderer.color = new Color(color.r, color.g, color.b, markerAlpha);
    }

    private void LateUpdate()
    {
        // 扉の前で立ち止まっている間は出さない。真上へ伸びる線が、扉の名前と入るキーの表示に重なる
        bool waitingAtDoor = StageDoor.Active != null && character != null && character.MoveInput == 0f;

        bool show = character != null && character.isActiveAndEnabled && character.IsAlive && !character.IsInGoal
            && character.IsGrounded && !character.IsPaused && !waitingAtDoor
            && Time.timeScale > 0f;      // ポーズ中はメニューの後ろに線が透けるので出さない

        // 立ち止まってしばらくしてから出す。歩いている間や止まった直後は出さない。いつも出ていると目ざわりになる
        bool still = show && character.MoveInput == 0f;
        stillTime = still ? stillTime + Time.deltaTime : 0f;
        if (!show || stillTime < GameTuning.Instance.trajectoryDelay)
        {
            Hide();
            return;
        }

        // 向いている側の線は、止まっている間だけ出す。歩いている間は本線が同じ軌道になる
        if (facingWhenIdle && character.MoveInput != 0f)
        {
            Hide();
            return;
        }

        Vector2 landNormal;
        bool lands = facingWhenIdle
            ? character.PredictJump(character.Facing, points, maxSteps, out landNormal)
            : character.PredictJump(points, maxSteps, out landNormal);
        if (points.Count < 2)
        {
            Hide();
            return;
        }

        // 途中でトゲや落下に当たるなら、そこまでの線を赤く出す。スイッチに触れるなら、そこまでの線を出す。着地点は出さない
        PathEnd end = FindEnd(points, character.Half, out int last);
        if (end != PathEnd.Clear)
        {
            points.RemoveRange(last + 1, points.Count - last - 1);
            lands = false;
        }
        else if (lands && character.CoveredBySpikes(points[points.Count - 1], landNormal))
        {
            // トゲの下の床の角に降りると、触れなくてもやられる
            end = PathEnd.Danger;
            lands = false;
        }
        SetDanger(end == PathEnd.Danger);

        int count = (points.Count - 1) / stride + 2;
        if (buffer.Length < count) buffer = new Vector3[count];

        int n = 0;
        for (int i = 0; i < points.Count - 1; i += stride)
        {
            buffer[n++] = points[i];
        }
        buffer[n++] = points[points.Count - 1];

        line.enabled = true;
        line.positionCount = n;
        line.SetPositions(buffer);

        if (landingMarker != null)
        {
            landingMarker.gameObject.SetActive(lands);
            if (lands)
            {
                // 着地したときのキャラと同じ向き（画面に対してまっすぐ）で置く
                landingMarker.position = points[points.Count - 1];
                Camera cam = Camera.main;
                float angle = cam != null ? cam.transform.eulerAngles.z : 0f;
                landingMarker.rotation = Quaternion.Euler(0f, 0f, angle);
            }
        }
    }

    /// <summary>
    /// 軌道の途中で、線がそこで終わる最初の点を探す。トゲ・落下は Danger、動きが変わる物は Changes。無ければ Clear。
    /// 1コマで動くのは最大0.5マスほどで、箱（0.8）とトゲ（0.6）の大きさより短いので、点の間で素通りすることはない
    /// </summary>
    private PathEnd FindEnd(List<Vector2> path, float half, out int last)
    {
        Vector2 size = new Vector2(half * 2f, half * 2f);

        // 初めから触れている物は、離れて入り直すまで切り替わらない
        touchedAtStart.Clear();
        int count = Physics2D.OverlapBox(path[0], size, 0f, touchFilter, touchHits);
        for (int k = 0; k < count; k++) touchedAtStart.Add(touchHits[k]);

        for (int i = 1; i < path.Count; i++)
        {
            last = i;
            count = Physics2D.OverlapBox(path[i], size, 0f, touchFilter, touchHits);
            bool changes = false;
            for (int k = 0; k < count; k++)
            {
                Collider2D hit = touchHits[k];
                if (hit == null || !hit.isTrigger) continue;
                if (hit.GetComponent<Spike>() != null || hit.GetComponent<FallZone>() != null) return PathEnd.Danger;
                if (!changes && !touchedAtStart.Contains(hit)) changes = ChangesPath(hit, path, i, half);
            }
            if (changes) return PathEnd.Changes;

            for (int k = touchedAtStart.Count - 1; k >= 0; k--)
            {
                if (System.Array.IndexOf(touchHits, touchedAtStart[k], 0, count) < 0) touchedAtStart.RemoveAt(k);
            }
        }

        last = path.Count - 1;
        return PathEnd.Clear;
    }

    /// <summary>
    /// i 番目の点で触れた物が、その先の飛び方を変えるか
    /// </summary>
    private static bool ChangesPath(Collider2D hit, List<Vector2> path, int i, float half)
    {
        float later = i * Time.fixedDeltaTime;
        if (hit.TryGetComponent(out GravitySwitch gravitySwitch)) return gravitySwitch.CanToggleIn(later);
        if (hit.TryGetComponent(out WallButton button))
        {
            return button.CanToggleIn(later) && ToggleableWall.AnyNear(button.ChannelId, path, i, half);
        }
        return hit.GetComponent<Goal>() != null;
    }

    private void SetDanger(bool danger)
    {
        if (danger == showingDanger) return;
        showingDanger = danger;
        if (danger)
        {
            Color red = VisualTheme.Instance.trajectoryDanger;
            // ふだんの線は薄い。危ないときは見落とさないよう、テーマの濃さのまま出す
            line.startColor = red;
            line.endColor = red;
        }
        else
        {
            line.startColor = safeStart;
            line.endColor = safeEnd;
        }
    }

    private void Hide()
    {
        if (line.enabled) line.enabled = false;
        if (landingMarker != null && landingMarker.gameObject.activeSelf)
        {
            landingMarker.gameObject.SetActive(false);
        }
    }

    private void OnDisable()
    {
        if (line != null) line.enabled = false;
        if (landingMarker != null) landingMarker.gameObject.SetActive(false);
    }
}
