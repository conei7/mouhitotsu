using UnityEngine;
using UnityEngine.EventSystems;
using UnityEngine.UI;

/// <summary>
/// ボタンの手ざわり。マウスを乗せるかキーで選ぶと少し大きくなり、押すと縮む。
/// 一時停止中も動くように、時間は Time.unscaledDeltaTime で進める
/// </summary>
[DisallowMultipleComponent]
public class UiPress : MonoBehaviour, IPointerEnterHandler, IPointerExitHandler, IPointerDownHandler, IPointerUpHandler,
    ISelectHandler, IDeselectHandler
{
    [Tooltip("マウスを乗せたとき・選んだときの大きさ")]
    [SerializeField] private float hoverScale = 1.04f;
    [Tooltip("押している間の大きさ")]
    [SerializeField] private float pressScale = 0.94f;
    [Tooltip("大きさが変わる速さ（大きいほど速い）")]
    [SerializeField] private float speed = 20f;

    private Selectable selectable;
    private Vector3 baseScale = Vector3.one;
    private bool hover;
    private bool down;
    private bool selected;

    private void Awake()
    {
        selectable = GetComponent<Selectable>();
        baseScale = transform.localScale;
    }

    private void OnDisable()
    {
        hover = down = selected = false;
        transform.localScale = baseScale;
    }

    public void OnPointerEnter(PointerEventData eventData) => hover = true;

    public void OnPointerExit(PointerEventData eventData)
    {
        hover = false;
        down = false;
    }

    public void OnPointerDown(PointerEventData eventData)
    {
        if (eventData.button == PointerEventData.InputButton.Left) down = true;
    }

    public void OnPointerUp(PointerEventData eventData) => down = false;

    public void OnSelect(BaseEventData eventData) => selected = true;

    public void OnDeselect(BaseEventData eventData) => selected = false;

    private void Update()
    {
        bool usable = selectable == null || selectable.IsInteractable();
        float target = !usable ? 1f : down ? pressScale : (hover || selected) ? hoverScale : 1f;
        float k = 1f - Mathf.Exp(-speed * Time.unscaledDeltaTime);
        transform.localScale = Vector3.Lerp(transform.localScale, baseScale * target, k);
    }
}
