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

    private bool down;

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
        down = false;
        Refresh();
    }

    private void OnDisable()
    {
        if (down && !toggle) GameInput.SetHeld(action, false);
        down = false;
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
            down = true;
            GameInput.SetHeld(action, true);
        }
        Refresh();
    }

    /// <summary>押したままの指が入ってきた。マウスは押しているときだけ数える</summary>
    public void OnPointerEnter(PointerEventData eventData)
    {
        if (!Slides || down) return;
        if (eventData.pointerId < 0 && !Input.GetMouseButton(0)) return;
        down = true;
        GameInput.SetHeld(action, true);
        Refresh();
    }

    public void OnPointerUp(PointerEventData eventData) { Release(); }
    public void OnPointerExit(PointerEventData eventData) { Release(); }

    private void Release()
    {
        if (toggle || !down) return;
        down = false;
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
        if (background != null) background.color = GameInput.IsHeld(action) ? pressedColor : normalColor;
    }
}
