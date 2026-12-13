using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// 背景の方眼をゆっくり流す。RawImage の uvRect を動かす。
/// 方眼のマスの大きさは cell（Canvas の単位）で決め、画面の大きさが変わっても同じにする
/// </summary>
[RequireComponent(typeof(RawImage))]
public class UiDrift : MonoBehaviour
{
    [Tooltip("方眼の1マスの大きさ（Canvas の単位）")]
    [SerializeField] private float cell = 96f;
    [Tooltip("流れる速さ（マス/秒）")]
    [SerializeField] private Vector2 velocity = new Vector2(0.06f, -0.04f);

    private RawImage image;
    private RectTransform rect;
    private Vector2 offset;

    private void Awake()
    {
        image = GetComponent<RawImage>();
        rect = (RectTransform)transform;
    }

    private void Update()
    {
        offset += velocity * Time.unscaledDeltaTime;
        offset.x = Mathf.Repeat(offset.x, 1f);
        offset.y = Mathf.Repeat(offset.y, 1f);
        Vector2 size = rect.rect.size;
        image.uvRect = new Rect(offset, new Vector2(size.x / cell, size.y / cell));
    }
}
