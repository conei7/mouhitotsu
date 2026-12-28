using System.Collections.Generic;
using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

/// <summary>
/// 画面上のボタン1つ。押している間 GameInput に伝える。toggle を入れると、押すたびに入り切りする（ゆっくり歩く用）。
/// 左右のボタンは、指を離さずに滑らせて入っても効く（左から右への切り返しと、外へずれた指の戻り）
/// </summary>
public class TouchButton : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IPointerEnterHandler, IPointerExitHandler
{
    [SerializeField] private GameInput.Action action;
    [Tooltip("押すたびに入り切りする")]
    [SerializeField] private bool toggle;
    [SerializeField] private Graphic background;
    [SerializeField] private Color normalColor = new Color(1f, 1f, 1f, 0.13f);
    [SerializeField] private Color pressedColor = new Color(1f, 1f, 1f, 0.4f);

    // 今このボタンに乗っている指。1本が離れても、ほかの指が残っていれば押したままにする
    private readonly List<int> pointers = new List<int>();
    private bool lit;

    /// <summary>今押すと働くことを、明るくして知らせる</summary>
    public bool Lit
    {
        set
        {
            if (lit == value) return;
            lit = value;
            Refresh();
        }
    }

    private bool Slides => action == GameInput.Action.Left || action == GameInput.Action.Right;

    private void Awake()
    {
        if (background != null) background.raycastPadding = -Reach();
    }

    /// <summary>見た目より外側まで効かせる幅（左・下・右・上）。左右とジャンプは画面のふちまで、となりのボタンとの間は半分ずつ</summary>
    private Vector4 Reach()
    {
        switch (action)
        {
            case GameInput.Action.Left: return new Vector4(40f, 40f, 10f, 12f);
            case GameInput.Action.Right: return new Vector4(10f, 40f, 40f, 12f);
            case GameInput.Action.Jump: return new Vector4(10f, 40f, 40f, 30f);
            default: return Vector4.zero;
        }
    }

    private void OnEnable()
    {
        pointers.Clear();
        Refresh();
    }

    private void OnDisable()
    {
        if (pointers.Count > 0) GameInput.SetHeld(action, false);
        pointers.Clear();
    }

    public void OnPointerDown(PointerEventData eventData)
    {
        GameInput.Press(action);
        if (toggle)
        {
            GameInput.SetHeld(action, !GameInput.IsHeld(action));
        }
        else
        {
            Hold(eventData.pointerId);
        }
        Refresh();
    }

    /// <summary>押したままの指が入ってきた。マウスは押しているときだけ数える</summary>
    public void OnPointerEnter(PointerEventData eventData)
    {
        if (!Slides) return;
        if (eventData.pointerId < 0 && !Input.GetMouseButton(0)) return;
        Hold(eventData.pointerId);
    }

    public void OnPointerUp(PointerEventData eventData) { Release(eventData.pointerId); }
    public void OnPointerExit(PointerEventData eventData) { Release(eventData.pointerId); }

    private void Hold(int pointer)
    {
        if (!pointers.Contains(pointer)) pointers.Add(pointer);
        GameInput.SetHeld(action, true);
        Refresh();
    }

    private void Release(int pointer)
    {
        if (!pointers.Remove(pointer) || pointers.Count > 0) return;
        GameInput.SetHeld(action, false);
        Refresh();
    }

    private void Update()
    {
        // 入り切りのボタンは、ほかの所で切られることがある（場面が変わったとき）
        if (toggle) Refresh();
    }

    private void Refresh()
    {
        if (background != null) background.color = GameInput.IsHeld(action) || lit ? pressedColor : normalColor;
    }
}
