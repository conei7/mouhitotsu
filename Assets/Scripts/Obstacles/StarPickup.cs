using UnityEngine;

/// <summary>
/// 取らなくてもクリアできる星（マップの記号は *）。面の星を全部取ってからゴールすると、その面を「星も取った」と覚える。
/// 覚えるのは StageManager.ClearCurrentStage。やられると場面ごと読み直すので、取った星も元に戻る。
/// 数は面を読み込むたびに RuntimeMapLoader が ResetCount で 0 に戻し、置いた星が Awake で数える。
/// </summary>
public class StarPickup : MonoBehaviour
{
    /// <summary>いまの面にある星の数</summary>
    public static int Total { get; private set; }
    /// <summary>いまの面で取った星の数</summary>
    public static int Collected { get; private set; }
    /// <summary>星のある面で、全部を取ったか</summary>
    public static bool AllCollected => Total > 0 && Collected >= Total;
    /// <summary>星の数が変わったとき（取ったとき）に呼ぶ。画面の隅の印を塗り替える</summary>
    public static event System.Action Changed;

    [SerializeField] private Color color = new Color(1f, 0.82f, 0.4f);

    private bool taken;

    public static void ResetCount()
    {
        Total = 0;
        Collected = 0;
        Changed?.Invoke();
    }

    private void Awake()
    {
        Total++;
        Changed?.Invoke();      // 画面の隅の表示が先に出来ていても、星の印を付け直す
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (taken || !other.TryGetComponent<CharacterBase>(out var player)) return;
        if (!player.IsAlive || player.IsInGoal) return;
        taken = true;
        Collected++;
        AudioManager.Instance?.PlaySelect();
        Effects.Burst(transform.position, color, 10, 6f, 0.45f, 0.18f);
        Effects.Ring(transform.position, color, 12, 4f, 0.35f, 0.14f);
        Changed?.Invoke();
        Destroy(gameObject);
    }
}
