using UnityEngine;
using UnityEngine.UI;

/// <summary>
/// 縦長の画面で、横に並んだものが切れないようにする。Canvas の幅が minWidth より狭くなるときだけ、全体を小さくする
/// </summary>
[RequireComponent(typeof(CanvasScaler))]
public class CanvasMinWidth : MonoBehaviour
{
    [Tooltip("切らずに見せたい幅（Canvas の単位）")]
    [SerializeField] private float minWidth = 1260f;

    private CanvasScaler scaler;
    private float usualMatch;
    private int lastWidth, lastHeight;

    private void Awake()
    {
        scaler = GetComponent<CanvasScaler>();
        usualMatch = scaler.matchWidthOrHeight;
        Apply();
    }

    private void Update()
    {
        if (Screen.width != lastWidth || Screen.height != lastHeight) Apply();
    }

    private void Apply()
    {
        lastWidth = Screen.width;
        lastHeight = Screen.height;
        if (lastWidth <= 0 || lastHeight <= 0) return;

        // CanvasScaler の倍率は、幅の比と高さの比を match で混ぜたもの（対数で混ぜる）
        float byWidth = Mathf.Log(lastWidth / scaler.referenceResolution.x);
        float byHeight = Mathf.Log(lastHeight / scaler.referenceResolution.y);
        float limit = Mathf.Log(lastWidth / minWidth);
        float match = usualMatch;
        if (byHeight > byWidth && Mathf.Lerp(byWidth, byHeight, match) > limit)
            match = Mathf.Clamp01((limit - byWidth) / (byHeight - byWidth));
        scaler.matchWidthOrHeight = match;
    }
}
