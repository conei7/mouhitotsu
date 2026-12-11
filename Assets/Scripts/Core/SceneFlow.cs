using System.Collections;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// 場面の切り替え。画面を背景色でさっと覆ってから読み込み、明けて見せる。
/// 覆い（Resources/ScreenFader）が無ければ、そのまま読み込む。
/// </summary>
public class SceneFlow : MonoBehaviour
{
    private const string FaderPrefabPath = "ScreenFader";

    [SerializeField] private CanvasGroup group;
    [Tooltip("通常の切り替え: 覆う時間と明ける時間（秒）")]
    [SerializeField] private float fadeOut = 0.15f;
    [SerializeField] private float fadeIn = 0.2f;
    [Tooltip("やり直しなど、急ぐ切り替え: 覆う時間と明ける時間（秒）")]
    [SerializeField] private float fastFadeOut = 0.07f;
    [SerializeField] private float fastFadeIn = 0.12f;

    private static SceneFlow instance;
    private bool busy;

    /// <summary>場面を切り替えている途中か。途中の Load は無視される</summary>
    public static bool IsBusy => instance != null && instance.busy;

    /// <summary>直前の切り替えが、やり直しのような速い切り替えだったか</summary>
    public static bool LastLoadWasFast { get; private set; }

    private static SceneFlow Get()
    {
        if (instance != null) return instance;

        GameObject prefab = Resources.Load<GameObject>(FaderPrefabPath);
        if (prefab == null) return null;

        GameObject go = Instantiate(prefab);
        DontDestroyOnLoad(go);
        instance = go.GetComponent<SceneFlow>();
        return instance;
    }

    /// <summary>
    /// 場面を切り替える。fast はやり直しのように待たせたくないとき
    /// </summary>
    public static void Load(string sceneName, bool fast = false)
    {
        SceneFlow flow = Get();
        if (flow == null || flow.group == null)
        {
            LastLoadWasFast = fast;
            SceneManager.LoadScene(sceneName);
            return;
        }

        if (flow.busy) return;
        LastLoadWasFast = fast;
        flow.StartCoroutine(flow.Run(sceneName, fast));
    }

    private IEnumerator Run(string sceneName, bool fast)
    {
        busy = true;
        group.blocksRaycasts = true;

        yield return Fade(group.alpha, 1f, fast ? fastFadeOut : fadeOut);
        SceneManager.LoadScene(sceneName);
        yield return null;
        yield return Fade(1f, 0f, fast ? fastFadeIn : fadeIn);

        group.blocksRaycasts = false;
        busy = false;
    }

    private IEnumerator Fade(float from, float to, float time)
    {
        float t = 0f;
        while (t < time)
        {
            t += Time.unscaledDeltaTime;
            group.alpha = Mathf.Lerp(from, to, Mathf.Clamp01(t / time));
            yield return null;
        }
        group.alpha = to;
    }
}
