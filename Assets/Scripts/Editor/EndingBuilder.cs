using System.Collections.Generic;
using System.Linq;
using TMPro;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;

/// <summary>
/// 終わりの場面（EndingScene）を組む（2026-12-23）。何度実行しても同じになる。
/// タイトルの場面を開いて要らないものを外し、置き直してから別の名前で保存する。
/// 背景・顔・題・記録の絵がタイトルとそろう。TitleScene は書き換えない
/// </summary>
public static class EndingBuilder
{
    private const string TitlePath = "Assets/Scenes/TitleScene.unity";
    private const string EndingPath = "Assets/Scenes/EndingScene.unity";

    // 記録の並び。タイトルの記録の窓にある部品の名前
    private static readonly string[] Stats = { "Clears", "Stars", "Jumps", "Switches", "Deaths", "Time" };

    [MenuItem("Mouhitotsu/終わりの場面を作る")]
    public static void Build()
    {
        var active = EditorSceneManager.GetActiveScene();
        if (active.isDirty)
        {
            Debug.LogWarning("EndingBuilder: 開いている場面に保存していない変更がある。保存してからやり直す: " + active.path);
            return;
        }
        string back = active.path;

        var scene = EditorSceneManager.OpenScene(TitlePath, OpenSceneMode.Single);
        GameObject canvas = null;
        foreach (GameObject root in scene.GetRootGameObjects())
        {
            if (root.name == "Canvas") canvas = root;
            else if (root.name != "Main Camera" && root.name != "EventSystem") Object.DestroyImmediate(root);
        }
        if (canvas == null) { Debug.LogError("EndingBuilder: タイトルに Canvas が無い"); return; }

        // タイトルの働き（設定・記録・スキン）を外す
        foreach (MonoBehaviour b in canvas.GetComponents<MonoBehaviour>())
            if (!(b is CanvasScaler) && !(b is GraphicRaycaster)) Object.DestroyImmediate(b);

        Transform c = canvas.transform;
        var face = c.Find("MotifFace").GetComponent<Image>();
        var title = c.Find("TitleText").GetComponent<TMP_Text>();
        Transform oldStats = c.Find("StatsPanel");
        oldStats.gameObject.SetActive(true);

        Place(title.rectTransform, new Vector2(0f, 330f), title.rectTransform.sizeDelta);
        const float faceSize = 110f, floorY = -70f;
        Place(face.rectTransform, new Vector2(0f, floorY + faceSize * 0.5f + 3f), new Vector2(faceSize, faceSize));

        Sprite white = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/WhiteSquare.png");
        Image floor = NewImage(c, "Floor", white, new Vector2(0f, floorY), new Vector2(420f, 6f), Color.white);
        Image down = NewImage(c, "DownArrow", Load("shape_switch_down_on"), new Vector2(-190f, 20f), new Vector2(84f, 84f), Color.white);
        Image up = NewImage(c, "UpArrow", Load("shape_switch_up_on"), new Vector2(190f, 20f), new Vector2(84f, 84f), Color.white);
        down.color = VisualTheme.Instance.switchOn;
        up.color = VisualTheme.Instance.switchOn;

        var sparks = new List<Image>();
        for (int i = 0; i < 14; i++) sparks.Add(NewImage(c, "Spark" + i, white, Vector2.zero, new Vector2(12f, 12f), Color.clear));

        // 記録: 絵を上、数を下に置いた6つを横に並べる
        var cells = new List<CanvasGroup>();
        var numbers = new Dictionary<string, TMP_Text>();
        const float step = 250f;
        for (int i = 0; i < Stats.Length; i++)
        {
            var cell = new GameObject("Stat" + Stats[i], typeof(RectTransform), typeof(CanvasGroup));
            cell.layer = canvas.layer;
            cell.transform.SetParent(c, false);
            Place((RectTransform)cell.transform, new Vector2((i - (Stats.Length - 1) * 0.5f) * step, -290f), new Vector2(step, 150f));
            var icon = (RectTransform)oldStats.Find(Stats[i] + "Icon");
            var number = (RectTransform)oldStats.Find(Stats[i]);
            icon.SetParent(cell.transform, false);
            number.SetParent(cell.transform, false);
            Place(icon, new Vector2(0f, 38f), icon.sizeDelta);
            Place(number, new Vector2(0f, -28f), new Vector2(step, 60f));
            var text = number.GetComponent<TMP_Text>();
            text.alignment = TextAlignmentOptions.Center;
            text.enableWordWrapping = false;
            var iconText = icon.GetComponent<TMP_Text>();
            if (iconText != null) iconText.alignment = TextAlignmentOptions.Center;
            numbers[Stats[i]] = text;
            var group = cell.GetComponent<CanvasGroup>();
            group.interactable = group.blocksRaycasts = false;
            cells.Add(group);
        }

        // 先へ進む印
        var next = new GameObject("Next", typeof(RectTransform), typeof(CanvasGroup));
        next.layer = canvas.layer;
        next.transform.SetParent(c, false);
        Place((RectTransform)next.transform, new Vector2(0f, -455f), new Vector2(200f, 70f));
        var mark = Object.Instantiate(c.Find("StartButton/Text (TMP)").gameObject, next.transform).GetComponent<TMP_Text>();
        mark.name = "Mark";
        Place(mark.rectTransform, Vector2.zero, new Vector2(200f, 70f));
        mark.color = Color.white;
        next.GetComponent<CanvasGroup>().blocksRaycasts = false;

        // 全体を覆う見えないボタン。どこを押しても進む
        Image press = NewImage(c, "PressAnywhere", null, Vector2.zero, Vector2.zero, Color.clear);
        press.rectTransform.anchorMin = Vector2.zero;
        press.rectTransform.anchorMax = Vector2.one;
        press.rectTransform.offsetMin = press.rectTransform.offsetMax = Vector2.zero;
        press.raycastTarget = true;
        var button = press.gameObject.AddComponent<Button>();
        button.transition = Selectable.Transition.None;
        button.navigation = new Navigation { mode = Navigation.Mode.None };

        // 使わなかったタイトルの部品を外す
        var keep = new HashSet<string> { "BgGrid", "BgVignette", "Panel", "MotifFace", "TitleText", "Floor", "DownArrow", "UpArrow", "Next", "PressAnywhere" };
        foreach (Transform child in c.Cast<Transform>().ToArray())
            if (!keep.Contains(child.name) && !child.name.StartsWith("Spark") && !child.name.StartsWith("Stat")) Object.DestroyImmediate(child.gameObject);
        foreach (string name in new[] { "StatsPanel", "StatsButton" })
        {
            Transform t = c.Find(name);
            if (t != null) Object.DestroyImmediate(t.gameObject);
        }
        face.transform.SetAsLastSibling();
        press.transform.SetAsLastSibling();

        var ending = canvas.AddComponent<EndingScreen>();
        UnityEventTools.AddVoidPersistentListener(button.onClick, new UnityAction(ending.Press));
        var so = new SerializedObject(ending);
        so.FindProperty("face").objectReferenceValue = face;
        so.FindProperty("floor").objectReferenceValue = floor.rectTransform;
        so.FindProperty("downArrow").objectReferenceValue = down;
        so.FindProperty("upArrow").objectReferenceValue = up;
        SetArray(so.FindProperty("sparks"), sparks);
        so.FindProperty("title").objectReferenceValue = title;
        SetArray(so.FindProperty("statCells"), cells);
        so.FindProperty("clears").objectReferenceValue = numbers["Clears"];
        so.FindProperty("stars").objectReferenceValue = numbers["Stars"];
        so.FindProperty("jumps").objectReferenceValue = numbers["Jumps"];
        so.FindProperty("switches").objectReferenceValue = numbers["Switches"];
        so.FindProperty("deaths").objectReferenceValue = numbers["Deaths"];
        so.FindProperty("time").objectReferenceValue = numbers["Time"];
        so.FindProperty("next").objectReferenceValue = next.GetComponent<CanvasGroup>();
        so.ApplyModifiedPropertiesWithoutUndo();

        EditorSceneManager.SaveScene(scene, EndingPath);
        var scenes = EditorBuildSettings.scenes.ToList();
        if (!scenes.Any(s => s.path == EndingPath))
        {
            scenes.Add(new EditorBuildSettingsScene(EndingPath, true));
            EditorBuildSettings.scenes = scenes.ToArray();
        }
        AssetDatabase.SaveAssets();
        if (!string.IsNullOrEmpty(back)) EditorSceneManager.OpenScene(back, OpenSceneMode.Single);
        Debug.Log("終わりの場面を作った: " + EndingPath);
    }

    private static Sprite Load(string name) => AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/" + name + ".png");

    private static void SetArray<T>(SerializedProperty property, List<T> items) where T : Object
    {
        property.arraySize = items.Count;
        for (int i = 0; i < items.Count; i++) property.GetArrayElementAtIndex(i).objectReferenceValue = items[i];
    }

    private static void Place(RectTransform rt, Vector2 position, Vector2 size)
    {
        rt.anchorMin = rt.anchorMax = rt.pivot = new Vector2(0.5f, 0.5f);
        rt.sizeDelta = size;
        rt.anchoredPosition = position;
    }

    private static Image NewImage(Transform parent, string name, Sprite sprite, Vector2 position, Vector2 size, Color color)
    {
        var go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer), typeof(Image));
        go.layer = parent.gameObject.layer;
        go.transform.SetParent(parent, false);
        var image = go.GetComponent<Image>();
        image.sprite = sprite;
        image.color = color;
        image.raycastTarget = false;
        Place(image.rectTransform, position, size);
        return image;
    }
}
