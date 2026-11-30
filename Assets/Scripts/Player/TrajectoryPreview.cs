using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 今ジャンプしたらどこへ飛ぶかを点線で見せる。
/// 空中操作がないので、跳ぶ前に着地点を読めるようにする。
/// LineRenderer と着地マーカーはプレハブ側に置き、ここでは位置だけを更新する。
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

    private void Awake()
    {
        line = GetComponent<LineRenderer>();
        line.useWorldSpace = true;
        if (character == null) character = GetComponentInParent<CharacterBase>();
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
