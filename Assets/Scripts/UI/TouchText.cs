using TMPro;
using UnityEngine;

/// <summary>
/// キーの案内の文字に付ける。指で操作しているときは、別の文字に替えるか消す
/// </summary>
[RequireComponent(typeof(TextMeshProUGUI))]
public class TouchText : MonoBehaviour
{
    [Tooltip("指で操作しているときの文字。UiText の書き方で書く。空なら消す")]
    [SerializeField] private string touchText = "";

    private TextMeshProUGUI label;
    private string keyText;
    private bool applied;

    private void Awake()
    {
        label = GetComponent<TextMeshProUGUI>();
        keyText = label.text;
    }

    private void OnEnable() { Apply(); }
    private void Update() { Apply(); }

    private void Apply()
    {
        if (applied == GameInput.TouchMode) return;
        applied = GameInput.TouchMode;
        label.text = applied ? UiText.Format(touchText) : keyText;
    }
}
