using UnityEngine;
using System.Collections.Generic;

/// <summary>
/// オン/オフ切り替え可能な壁
/// 同じチャンネルIDのWallButtonで制御される
/// チャンネルに応じて自動的に色が設定される
/// </summary>
public class ToggleableWall : MonoBehaviour
{
    [Header("Channel Settings")]
    [Tooltip("同じチャンネルIDのボタンで制御される (0-9)")]
    [SerializeField] private int channelId = 0;

    [Header("Initial State")]
    [Tooltip("ゲーム開始時にオンかオフか")]
    [SerializeField] private bool startEnabled = true;

    [Header("Sprites")]
    [Tooltip("有効状態のスプライト")]
    [SerializeField] private Sprite enabledSprite;
    [Tooltip("無効状態のスプライト")]
    [SerializeField] private Sprite disabledSprite;

    private SpriteRenderer spriteRenderer;
    private Collider2D wallCollider;
    private bool isEnabled;

    // 閉まりたいが、中にプレイヤーか箱がいるので待っている
    private bool waitingToClose;
    private static readonly Collider2D[] overlapBuffer = new Collider2D[8];
    private const float OccupiedCheckSize = 0.9f;

    /// <summary>当たり判定が入っているか（閉じていて、待ってもいない）</summary>
    public bool IsSolid => isEnabled && !waitingToClose;

    // 全てのToggleableWallを管理（チャンネルID別）
    private static Dictionary<int, List<ToggleableWall>> allWalls = new Dictionary<int, List<ToggleableWall>>();

    // チャンネルトグルイベント（結合壁用）
    public static event System.Action<int> OnChannelToggled;

    public int ChannelId => channelId;
    public bool IsEnabled => isEnabled;

    /// <summary>
    /// チャンネルIDを設定（配置時に呼び出し）
    /// </summary>
    public void SetChannelId(int id)
    {
        // 既存のリストから削除
        if (allWalls.ContainsKey(channelId))
        {
            allWalls[channelId].Remove(this);
            if (allWalls[channelId].Count == 0)
            {
                allWalls.Remove(channelId);
            }
        }

        channelId = Mathf.Clamp(id, 0, ChannelColors.ColorCount - 1);

        // 新しいリストに追加
        if (!allWalls.ContainsKey(channelId))
        {
            allWalls[channelId] = new List<ToggleableWall>();
        }
        if (!allWalls[channelId].Contains(this))
        {
            allWalls[channelId].Add(this);
        }

        UpdateVisual();
    }

    private void Awake()
    {
        spriteRenderer = GetComponent<SpriteRenderer>();
        wallCollider = GetComponent<Collider2D>();
        
        isEnabled = startEnabled;
        UpdateVisual();
    }

    private void Start()
    {
        // 開始時に色を適用
        UpdateVisual();
    }

    private void OnEnable()
    {
        if (!allWalls.ContainsKey(channelId))
        {
            allWalls[channelId] = new List<ToggleableWall>();
        }
        if (!allWalls[channelId].Contains(this))
        {
            allWalls[channelId].Add(this);
        }
    }

    private void OnDisable()
    {
        if (allWalls.ContainsKey(channelId))
        {
            allWalls[channelId].Remove(this);
            if (allWalls[channelId].Count == 0)
            {
                allWalls.Remove(channelId);
            }
        }
    }

    /// <summary>
    /// 壁の状態を切り替え
    /// </summary>
    public void Toggle()
    {
        isEnabled = !isEnabled;
        waitingToClose = isEnabled && IsOccupied();
        UpdateVisual();
        ShowToggle();
    }

    /// <summary>
    /// ボタンで切り替わった壁から粒を出す。離れた所のボタンや箱が押しても、どの壁が変わったかが目に入る（2026-12-22）。
    /// 開くときはほどけて散り、閉まるときはまわりから寄って固まる。当たり判定は変えない
    /// </summary>
    private void ShowToggle()
    {
        Color color = ChannelColors.GetColor(channelId);
        color.a = 0.85f;
        if (isEnabled) Effects.Converge(transform.position, color, 4, 0.9f, 0.22f, 0.13f);
        else Effects.Burst(transform.position, color, 5, 3.5f, 0.32f, 0.14f);
    }

    private void FixedUpdate()
    {
        if (!waitingToClose) return;
        if (IsOccupied()) return;

        waitingToClose = false;
        UpdateVisual();
    }

    /// <summary>
    /// このマスの中にプレイヤーか箱がいるか。いる間に閉めると、中に埋まって動けなくなる
    /// </summary>
    private bool IsOccupied()
    {
        int count = Physics2D.OverlapBoxNonAlloc(transform.position, Vector2.one * OccupiedCheckSize, 0f, overlapBuffer);
        for (int i = 0; i < count; i++)
        {
            Collider2D other = overlapBuffer[i];
            if (other == null || other == wallCollider) continue;
            if (other.GetComponentInParent<CharacterBase>() != null || other.GetComponentInParent<Box>() != null) return true;
        }
        return false;
    }

    /// <summary>
    /// 壁の状態を設定
    /// </summary>
    public void SetEnabled(bool enabled)
    {
        isEnabled = enabled;
        waitingToClose = false;
        UpdateVisual();
    }

    /// <summary>
    /// 初期状態を設定（配置時に呼び出し）
    /// </summary>
    public void SetInitialState(bool enabled)
    {
        startEnabled = enabled;
        isEnabled = enabled;
        waitingToClose = false;
        UpdateVisual();
    }

    /// <summary>
    /// 初期状態にリセット
    /// </summary>
    public void ResetToInitial()
    {
        isEnabled = startEnabled;
        waitingToClose = false;
        UpdateVisual();
    }

    private void UpdateVisual()
    {
        // コライダーの有効/無効
        if (wallCollider != null)
        {
            wallCollider.enabled = IsSolid;
        }

        if (spriteRenderer == null) return;

        // スプライトを切り替え
        if (enabledSprite != null && disabledSprite != null)
        {
            spriteRenderer.sprite = isEnabled ? enabledSprite : disabledSprite;
        }

        // チャンネル色を適用
        if (isEnabled)
        {
            spriteRenderer.color = ChannelColors.GetColor(channelId);
        }
        else
        {
            spriteRenderer.color = ChannelColors.GetDisabledColor(channelId);
        }
    }

    /// <summary>
    /// スプライトを設定（エディタから呼び出し用）
    /// </summary>
    public void SetSprites(Sprite enabled, Sprite disabled)
    {
        enabledSprite = enabled;
        disabledSprite = disabled;
        UpdateVisual();
    }

    /// <summary>
    /// 指定チャンネルの全ての壁を切り替え
    /// </summary>
    public static void ToggleChannel(int channelId)
    {
        if (allWalls.TryGetValue(channelId, out List<ToggleableWall> walls))
        {
            foreach (var wall in walls)
            {
                wall.Toggle();
            }
        }

        // イベントを発火（結合壁グループに通知）
        OnChannelToggled?.Invoke(channelId);
    }

    /// <summary>
    /// path の from 番目から先で、半分の大きさ half の箱がこのチャンネルの壁のマスに触れるか。
    /// 触れるなら、ボタンで壁が切り替わると飛び方が変わる。予告線が使う
    /// </summary>
    public static bool AnyNear(int channelId, List<Vector2> path, int from, float half)
    {
        if (!allWalls.TryGetValue(channelId, out List<ToggleableWall> walls)) return false;
        float reach = half + 0.5f + 0.06f;
        foreach (var wall in walls)
        {
            Vector2 cell = wall.transform.position;
            for (int i = from; i < path.Count; i++)
            {
                if (Mathf.Abs(path[i].x - cell.x) < reach && Mathf.Abs(path[i].y - cell.y) < reach) return true;
            }
        }
        return false;
    }

    /// <summary>
    /// 指定チャンネルの全ての壁の状態を設定
    /// </summary>
    public static void SetChannelEnabled(int channelId, bool enabled)
    {
        if (allWalls.TryGetValue(channelId, out List<ToggleableWall> walls))
        {
            foreach (var wall in walls)
            {
                wall.SetEnabled(enabled);
            }
        }
    }

    /// <summary>
    /// 全ての壁を初期状態にリセット
    /// </summary>
    public static void ResetAllWalls()
    {
        foreach (var channel in allWalls.Values)
        {
            foreach (var wall in channel)
            {
                wall.ResetToInitial();
            }
        }
    }

    /// <summary>
    /// 静的リストをクリア（シーン遷移時用）
    /// </summary>
    public static void ClearAllWallsRegistry()
    {
        allWalls.Clear();
    }

    private void OnValidate()
    {
        if (spriteRenderer == null)
            spriteRenderer = GetComponent<SpriteRenderer>();
        if (wallCollider == null)
            wallCollider = GetComponent<Collider2D>();
        
        // エディタでチャンネルIDを変更したら色を更新
        channelId = Mathf.Clamp(channelId, 0, 9);
        isEnabled = startEnabled;
        UpdateVisual();
    }
}
