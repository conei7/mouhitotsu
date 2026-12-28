using UnityEngine;
using UnityEngine.UI;
using UnityEngine.EventSystems;
using TMPro;
using System.Collections.Generic;

/// <summary>
/// 面の一覧。マップ部屋を通らずに、どの面へもすぐ入れる。
/// ここから入った面は、クリアするとこの一覧へ戻る（StageManager.FromList）。
/// 戻ったときは、クリアした面の次のボタンを選んだ状態にする。続けて Enter で次の面へ入れる
/// </summary>
public class StageSelectUI : MonoBehaviour
{
    [Header("UI References")]
    [SerializeField] private RectTransform contentParent; // ScrollViewのContent
    [SerializeField] private GameObject stageButtonPrefab; // ボタンのプレハブ
    [SerializeField] private string titleSceneName = "TitleScene";

    /// <summary>最後にこの一覧から入った面。戻ったときに、その面かその次を選ぶ</summary>
    private static string lastPickedId;

    /// <summary>一覧を通らずに一覧から入ったことにした面（ブラウザの批評の表の「遊ぶ」）。戻ったときに次の面を選ぶ</summary>
    public static void Remember(string stageId) => lastPickedId = stageId;

    private readonly List<Button> buttons = new List<Button>();
    private readonly List<string> ids = new List<string>();
    private ScrollRect scroll;
    private GameObject lastSelected;

    private void Start()
    {
        scroll = contentParent != null ? contentParent.GetComponentInParent<ScrollRect>() : null;
        GenerateStageList();
        SelectReturnedStage();
    }

    private void GenerateStageList()
    {
        // 既存のボタンをクリア（もしあれば）
        foreach (Transform child in contentParent)
        {
            Destroy(child.gameObject);
        }

        if (StageDatabase.Instance == null)
        {
            Debug.LogError("StageDatabase not found!");
            return;
        }

        // 扉の無い候補の面とパーツ置き場は、遊ぶ人には出さない（2026-12-28）
        var stages = StageDatabase.Instance.GetAllStages();
        if (!DebugMode.Enabled) stages = stages.FindAll(s => StageDatabase.Instance.IsMainStage(s));
        GridLayoutGroup grid = contentParent.GetComponent<GridLayoutGroup>();
        int columns = grid != null && grid.constraint == GridLayoutGroup.Constraint.FixedColumnCount ? grid.constraintCount : 0;
        int placed = 0;
        int world = -1;

        foreach (var stage in stages)
        {
            // ワールドごとに行を改める。前のワールドの行の残りを空けておく
            if (columns > 0 && world >= 0 && stage.world != world)
            {
                while (placed % columns != 0)
                {
                    var gap = new GameObject("Gap", typeof(RectTransform));
                    gap.transform.SetParent(contentParent, false);
                    placed++;
                }
            }
            world = stage.world;
            placed++;

            // ボタン生成
            GameObject btnObj = Instantiate(stageButtonPrefab, contentParent);
            btnObj.name = $"Btn_{stage.id}";

            // テキスト設定
            TextMeshProUGUI btnText = btnObj.GetComponentInChildren<TextMeshProUGUI>();
            if (btnText != null)
            {
                btnText.text = StageDatabase.Instance.GetStageCode(stage) + UiText.StarMark(stage);
            }

            // クリア済みの印
            Transform clearMark = btnObj.transform.Find("ClearMark");
            if (clearMark != null)
            {
                bool cleared = StageManager.IsCleared(stage);
                clearMark.gameObject.SetActive(cleared);
            }

            Button btn = btnObj.GetComponent<Button>();
            StageData picked = stage; // ローカル変数にキャプチャ

            btn.onClick.AddListener(() => OnStageClicked(picked));
            buttons.Add(btn);
            ids.Add(stage.id);
        }
    }

    /// <summary>
    /// 一覧から入った面から戻ったら、その面のボタンを選ぶ。クリアして戻ったなら次の面のボタンを選ぶ。
    /// 初めて開いたときは先頭を選ぶ。キーだけでも選べるようにする
    /// </summary>
    private void SelectReturnedStage()
    {
        if (buttons.Count == 0 || EventSystem.current == null) return;
        int index = lastPickedId != null ? ids.IndexOf(lastPickedId) : -1;
        bool cleared = index >= 0 && StageManager.JustClearedStage > 0
            && StageManager.CurrentStageId == lastPickedId;
        // 一覧ではマップ部屋の演出を使わない。残すと、後で部屋に入ったときに関所の演出が出てしまう
        StageManager.JustClearedStage = 0;
        StageManager.JustClearedFirstTime = false;
        if (cleared && index + 1 < buttons.Count) index++;
        if (index < 0) index = 0;

        Canvas.ForceUpdateCanvases();
        EventSystem.current.SetSelectedGameObject(buttons[index].gameObject);
        ScrollTo(buttons[index].transform as RectTransform, true);
    }

    private void Update()
    {
        // キーで選んだボタンが見えるように、一覧を送る
        GameObject selected = EventSystem.current != null ? EventSystem.current.currentSelectedGameObject : null;
        if (selected == lastSelected) return;
        lastSelected = selected;
        if (selected != null && selected.transform.parent == contentParent)
            ScrollTo(selected.transform as RectTransform, false);
    }

    /// <summary>ボタンが見える所まで一覧を送る。center なら真ん中に出す</summary>
    private void ScrollTo(RectTransform target, bool center)
    {
        if (scroll == null || target == null) return;
        RectTransform view = scroll.viewport != null ? scroll.viewport : (RectTransform)scroll.transform;
        float overflow = contentParent.rect.height - view.rect.height;
        if (overflow <= 0f) return;

        // ボタンの上下の端を、Content の上端からの距離で測る
        Vector3[] corners = new Vector3[4];
        target.GetWorldCorners(corners);
        float top = Mathf.Max(0f, contentParent.rect.yMax - contentParent.InverseTransformPoint(corners[1]).y);
        float bottom = contentParent.rect.yMax - contentParent.InverseTransformPoint(corners[0]).y;

        float shown = contentParent.anchoredPosition.y; // 上端からどれだけ送っているか
        float height = view.rect.height;
        float margin = 12f;
        float next = shown;
        if (center) next = (top + bottom) * 0.5f - height * 0.5f;
        else if (top - margin < shown) next = top - margin;
        else if (bottom + margin > shown + height) next = bottom + margin - height;
        next = Mathf.Clamp(next, 0f, overflow);
        if (Mathf.Approximately(next, shown)) return;

        scroll.StopMovement();
        scroll.verticalNormalizedPosition = 1f - next / overflow;
    }

    private void OnStageClicked(StageData stage)
    {
        AudioManager.Instance?.PlaySelect();
        lastPickedId = stage.id;
        StageManager.GoToStageFromList(stage);
    }

    public void OnBackClicked()
    {
        AudioManager.Instance?.PlaySelect();
        SceneFlow.Load(titleSceneName);
    }
}
