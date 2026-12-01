using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

/// <summary>
/// 画面上のボタン1つ。押している間 GameInput に伝える。toggle を入れると、押すたびに入り切りする（ゆっくり歩く用）
/// </summary>
public class TouchButton : MonoBehaviour, IPointerDownHandler, IPointerUpHandler, IPointerExitHandler
{
    [SerializeField] private GameInput.Action action;
    [Tooltip("押すたびに入り切りする")]
    [SerializeField] private bool toggle;
    [SerializeField] private Graphic background;
    [SerializeField] private Color normalColor = new Color(1f, 1f, 1f, 0.13f);
    [SerializeField] private Color pressedColor = new Color(1f, 1f, 1f, 0.4f);

    private bool down;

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
