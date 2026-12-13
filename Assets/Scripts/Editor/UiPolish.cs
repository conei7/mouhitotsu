using System.Collections.Generic;
using TMPro;
using UnityEditor;
using UnityEditor.Events;
using UnityEditor.SceneManagement;
using UnityEngine;
using UnityEngine.Events;
using UnityEngine.UI;

/// <summary>
/// 画面の部品の見た目をまとめて整える（2026-12-13）。働きは変えない。
///   ボタン: 角の丸い板・下に影・押すと縮む（UiPress）
///   設定と記録の窓: 後ろを暗くし、丸い板に載せる。設定は暗い所を押すと閉じる
///   つまみ: 丸い溝と丸い玉。名前を左、つまみを右に並べる
///   タイトル・面を選ぶ画面・クリアの画面: ゆっくり流れる方眼と、周りを暗くする絵を敷く
/// 何度実行しても同じになる。絵は Assets/Sprites/UI にある（Python の PIL で作った）
/// </summary>
public static class UiPolish
{
    private const string Dir = "Assets/Sprites/UI/";
    private static readonly string[] Scenes =
    {
        "Assets/Scenes/TitleScene.unity",
        "Assets/Scenes/GameScene.unity",
        "Assets/Scenes/StageSelectScene.unity",
        "Assets/Scenes/ClearScene.unity",
        "Assets/Scenes/GameOverScene.unity",
    };
    private const string StageButtonPrefab = "Assets/Prefabs/StageButton.prefab";

    private const string OldKey = "<mark=#FFFFFF38 padding=\"25,25,4,4\">";
    private const string NewKey = "<mark=#A9B4FF33 padding=\"22,22,6,6\">";

    private static readonly Color Card = new Color(0.125f, 0.145f, 0.29f, 1f);
    private static readonly Color Dim = new Color(0.02f, 0.025f, 0.07f, 0.62f);
    private static readonly Color Track = new Color(0.055f, 0.067f, 0.15f, 1f);
    private static readonly Color Accent = new Color(0.965f, 0.831f, 0.557f, 1f);
    private static readonly Color ShadowColor = new Color(0f, 0f, 0.03f, 0.38f);

    private static Sprite round, pill, knob;
    private static Texture2D grid, vignette;

    [MenuItem("Mouhitotsu/UI の見た目を整える")]
    public static void Run()
    {
        var active = EditorSceneManager.GetActiveScene();
        if (active.isDirty)
        {
            Debug.LogWarning("UiPolish: 開いている場面に保存していない変更がある。保存してからやり直す: " + active.path);
            return;
        }
        string back = active.path;

        Import();
        round = AssetDatabase.LoadAssetAtPath<Sprite>(Dir + "ui_round.png");
        pill = AssetDatabase.LoadAssetAtPath<Sprite>(Dir + "ui_pill.png");
        knob = AssetDatabase.LoadAssetAtPath<Sprite>(Dir + "ui_knob.png");
        grid = AssetDatabase.LoadAssetAtPath<Texture2D>(Dir + "ui_grid.png");
        vignette = AssetDatabase.LoadAssetAtPath<Texture2D>(Dir + "ui_vignette.png");
        if (round == null || pill == null || knob == null || grid == null || vignette == null)
        {
            Debug.LogError("UiPolish: Assets/Sprites/UI の絵が読めない");
            return;
        }

        var log = new List<string>();
        foreach (string path in Scenes)
        {
            var scene = EditorSceneManager.OpenScene(path, OpenSceneMode.Single);
            int n = 0;
            foreach (var root in scene.GetRootGameObjects())
            {
                n += PolishTree(root.transform);
            }
            string name = System.IO.Path.GetFileNameWithoutExtension(path);
            if (name == "TitleScene") Title(scene);
            if (name == "TitleScene" || name == "StageSelectScene" || name == "ClearScene" || name == "GameOverScene") Backdrop(scene);
            EditorSceneManager.MarkSceneDirty(scene);
            EditorSceneManager.SaveScene(scene);
            log.Add(name + ": " + n);
        }

        var prefab = PrefabUtility.LoadPrefabContents(StageButtonPrefab);
        int p = PolishTree(prefab.transform);
        PrefabUtility.SaveAsPrefabAsset(prefab, StageButtonPrefab);
        PrefabUtility.UnloadPrefabContents(prefab);
        log.Add("StageButton: " + p);

        if (!string.IsNullOrEmpty(back)) EditorSceneManager.OpenScene(back, OpenSceneMode.Single);
        Debug.Log("UiPolish: " + string.Join(", ", log));
    }

    // ---------------------------------------------------------------- 絵の読み込みの設定

    private static void Import()
    {
        Sprite9("ui_round.png", 24);
        Sprite9("ui_pill.png", 19);
        Sprite9("ui_knob.png", 0);
        Texture("ui_grid.png", TextureWrapMode.Repeat);
        Texture("ui_vignette.png", TextureWrapMode.Clamp);
    }

    private static void Sprite9(string file, int border)
    {
        var ti = (TextureImporter)AssetImporter.GetAtPath(Dir + file);
        if (ti == null) return;
        ti.textureType = TextureImporterType.Sprite;
        ti.spriteImportMode = SpriteImportMode.Single;
        ti.spriteBorder = new Vector4(border, border, border, border);
        ti.spritePixelsPerUnit = 100;
        ti.mipmapEnabled = false;
        ti.alphaIsTransparency = true;
        ti.filterMode = FilterMode.Bilinear;
        ti.wrapMode = TextureWrapMode.Clamp;
        ti.textureCompression = TextureImporterCompression.Uncompressed;
        ti.SaveAndReimport();
    }

    private static void Texture(string file, TextureWrapMode wrap)
    {
        var ti = (TextureImporter)AssetImporter.GetAtPath(Dir + file);
        if (ti == null) return;
        ti.textureType = TextureImporterType.Default;
        ti.mipmapEnabled = false;
        ti.alphaIsTransparency = true;
        ti.filterMode = FilterMode.Bilinear;
        ti.wrapMode = wrap;
        ti.textureCompression = TextureImporterCompression.Uncompressed;
        ti.SaveAndReimport();
    }

    // ---------------------------------------------------------------- どの場面にも同じにかけるもの

    private static int PolishTree(Transform root)
    {
        int n = 0;
        foreach (var img in root.GetComponentsInChildren<Image>(true))
        {
            if (!IsPlainSprite(img.sprite)) continue;
            bool button = img.GetComponent<Selectable>() != null && img.GetComponent<Slider>() == null && img.GetComponent<Scrollbar>() == null;
            bool touch = img.GetComponent<TouchButton>() != null;
            bool inSlider = img.GetComponentInParent<Slider>(true) != null;
            bool inScrollbar = img.GetComponentInParent<Scrollbar>(true) != null;
            if (inSlider || inScrollbar) continue;
            Round(img);
            if (button && !touch)
            {
                AddShadow(img.gameObject, new Vector2(0f, -6f), ShadowColor);
                if (img.GetComponent<UiPress>() == null) img.gameObject.AddComponent<UiPress>();
                var sel = img.GetComponent<Selectable>();
                var colors = sel.colors;
                colors.fadeDuration = 0.08f;
                sel.colors = colors;
            }
            n++;
        }
        foreach (var slider in root.GetComponentsInChildren<Slider>(true)) StyleSlider(slider);
        foreach (var bar in root.GetComponentsInChildren<Scrollbar>(true)) StyleScrollbar(bar);
        foreach (var text in root.GetComponentsInChildren<TMP_Text>(true))
        {
            if (text.text != null && text.text.Contains(OldKey))
            {
                text.text = text.text.Replace(OldKey, NewKey);
                EditorUtility.SetDirty(text);
            }
        }
        return n;
    }

    /// <summary>Unity の組み込みの四角（UISprite）か、前にこのスクリプトが入れた丸い板</summary>
    private static bool IsPlainSprite(Sprite s) => s != null && (s.name == "UISprite" || s == round);

    private static void Round(Image img)
    {
        img.sprite = round;
        img.type = Image.Type.Sliced;
        img.fillCenter = true;
        float h = Mathf.Min(img.rectTransform.rect.height, img.rectTransform.rect.width);
        // 角の丸みは高さの3割まで。低いボタンでも丸が潰れない
        img.pixelsPerUnitMultiplier = h > 0f ? Mathf.Max(1f, 24f / (h * 0.3f)) : 1f;
        EditorUtility.SetDirty(img);
    }

    private static void AddShadow(GameObject go, Vector2 distance, Color color)
    {
        var shadow = go.GetComponent<Shadow>();
        if (shadow == null) shadow = go.AddComponent<Shadow>();
        shadow.effectDistance = distance;
        shadow.effectColor = color;
        shadow.useGraphicAlpha = true;
        EditorUtility.SetDirty(shadow);
    }

    private static void StyleSlider(Slider slider)
    {
        var rt = (RectTransform)slider.transform;
        rt.sizeDelta = new Vector2(rt.sizeDelta.x, 36f);
        var bg = slider.transform.Find("Background") as RectTransform;
        if (bg != null)
        {
            Middle(bg, 14f);
            Pill(bg.GetComponent<Image>(), Track, 14f);
        }
        if (slider.fillRect != null)
        {
            var area = slider.fillRect.parent as RectTransform;
            if (area != null) Middle(area, 14f);
            slider.fillRect.sizeDelta = Vector2.zero;
            slider.fillRect.anchoredPosition = Vector2.zero;
            Pill(slider.fillRect.GetComponent<Image>(), Accent, 14f);
        }
        if (slider.handleRect != null)
        {
            var area = slider.handleRect.parent as RectTransform;
            if (area != null) Middle(area, 32f);
            slider.handleRect.sizeDelta = new Vector2(32f, 0f);
            var img = slider.handleRect.GetComponent<Image>();
            if (img != null)
            {
                img.sprite = knob;
                img.type = Image.Type.Simple;
                img.preserveAspect = true;
                img.color = Color.white;
                EditorUtility.SetDirty(img);
                AddShadow(img.gameObject, new Vector2(0f, -3f), ShadowColor);
            }
        }
        var colors = slider.colors;
        colors.highlightedColor = new Color(1f, 0.95f, 0.85f, 1f);
        colors.pressedColor = new Color(0.9f, 0.85f, 0.75f, 1f);
        colors.fadeDuration = 0.08f;
        slider.colors = colors;
        EditorUtility.SetDirty(slider);
    }

    private static void StyleScrollbar(Scrollbar bar)
    {
        var track = bar.GetComponent<Image>();
        Pill(track, new Color(0.169f, 0.2f, 0.345f, 0.45f), bar.direction == Scrollbar.Direction.BottomToTop || bar.direction == Scrollbar.Direction.TopToBottom
            ? ((RectTransform)bar.transform).rect.width : ((RectTransform)bar.transform).rect.height);
        if (bar.handleRect != null)
        {
            var img = bar.handleRect.GetComponent<Image>();
            if (img != null) Pill(img, img.color, 20f);
        }
    }

    /// <summary>横いっぱいで、縦は真ん中に h の高さ</summary>
    private static void Middle(RectTransform rt, float h)
    {
        rt.anchorMin = new Vector2(0f, 0.5f);
        rt.anchorMax = new Vector2(1f, 0.5f);
        rt.pivot = new Vector2(0.5f, 0.5f);
        rt.offsetMin = new Vector2(0f, -h * 0.5f);
        rt.offsetMax = new Vector2(0f, h * 0.5f);
    }

    private static void Pill(Image img, Color color, float height)
    {
        if (img == null) return;
        img.sprite = pill;
        img.type = Image.Type.Sliced;
        img.color = color;
        img.pixelsPerUnitMultiplier = height > 0f ? Mathf.Max(1f, 40f / height) : 1f;
        EditorUtility.SetDirty(img);
    }

    // ---------------------------------------------------------------- 場面ごと

    private static GameObject Find(UnityEngine.SceneManagement.Scene scene, string path)
    {
        foreach (var root in scene.GetRootGameObjects())
        {
            if (root.name == path) return root;
            if (!path.StartsWith(root.name + "/")) continue;
            var t = root.transform.Find(path.Substring(root.name.Length + 1));
            if (t != null) return t.gameObject;
        }
        return null;
    }

    private static Canvas MainCanvas(UnityEngine.SceneManagement.Scene scene)
    {
        foreach (var root in scene.GetRootGameObjects())
        {
            var c = root.GetComponent<Canvas>();
            if (c != null) return c;
        }
        return null;
    }

    private static void Title(UnityEngine.SceneManagement.Scene scene)
    {
        var canvas = MainCanvas(scene);
        var title = Find(scene, "Canvas/TitleText");
        if (title != null)
        {
            var tmp = title.GetComponent<TMP_Text>();
            tmp.text = "G(ravity)<color=#F6D48E>++</color>";
            EditorUtility.SetDirty(tmp);
        }

        var settings = Find(scene, "Canvas/SettingsPanel");
        if (settings != null)
        {
            ((RectTransform)settings.transform).sizeDelta = new Vector2(620f, 330f);
            var dim = Modal(settings, Dim);
            var button = dim.GetComponent<Button>();
            if (button == null) button = dim.AddComponent<Button>();
            button.transition = Selectable.Transition.None;
            var nav = button.navigation;
            nav.mode = Navigation.Mode.None;
            button.navigation = nav;
            var toggle = canvas != null ? canvas.GetComponent<SettingsToggle>() : null;
            if (toggle != null)
            {
                for (int i = button.onClick.GetPersistentEventCount() - 1; i >= 0; i--) UnityEventTools.RemovePersistentListener(button.onClick, i);
                UnityEventTools.AddVoidPersistentListener(button.onClick, new UnityAction(toggle.HideSettings));
            }
            EditorUtility.SetDirty(button);
            Row(settings, "MasterLabel", "MasterSlider", 90f);
            Row(settings, "BGMLabel", "BGMSlider", 0f);
            Row(settings, "SFXLabel", "SFXSlider", -90f);
        }

        var stats = Find(scene, "Canvas/StatsPanel");
        if (stats != null)
        {
            Modal(stats, Dim);
            // 記号と数の列が左に寄っていた。まん中に来るように右へ寄せる
            foreach (Transform child in stats.transform)
            {
                if (child.name == "Dim" || child.name == "Card") continue;
                var rt = (RectTransform)child;
                float x = child.name.EndsWith("Icon") ? -95f : -45f;
                rt.anchoredPosition = new Vector2(x, rt.anchoredPosition.y);
            }
        }
    }

    /// <summary>
    /// 窓の後ろを暗くし、丸い板に載せる。窓の Image は消さずに描かないだけにする（Button の押せる所は子の Dim と Card が受ける）
    /// </summary>
    private static GameObject Modal(GameObject panel, Color dimColor)
    {
        var own = panel.GetComponent<Image>();
        if (own != null)
        {
            own.enabled = false;
            EditorUtility.SetDirty(own);
        }

        var dim = Child(panel.transform, "Dim", 0);
        var drt = (RectTransform)dim.transform;
        drt.anchorMin = drt.anchorMax = new Vector2(0.5f, 0.5f);
        drt.sizeDelta = new Vector2(6000f, 6000f);
        drt.anchoredPosition = Vector2.zero;
        var dimImg = dim.GetComponent<Image>();
        if (dimImg == null) dimImg = dim.AddComponent<Image>();
        dimImg.sprite = null;
        dimImg.color = dimColor;
        dimImg.raycastTarget = true;
        EditorUtility.SetDirty(dimImg);

        var card = Child(panel.transform, "Card", 1);
        var crt = (RectTransform)card.transform;
        crt.anchorMin = Vector2.zero;
        crt.anchorMax = Vector2.one;
        crt.offsetMin = crt.offsetMax = Vector2.zero;
        var cardImg = card.GetComponent<Image>();
        if (cardImg == null) cardImg = card.AddComponent<Image>();
        cardImg.sprite = round;
        cardImg.type = Image.Type.Sliced;
        cardImg.pixelsPerUnitMultiplier = 0.8f;
        cardImg.color = Card;
        cardImg.raycastTarget = true;
        EditorUtility.SetDirty(cardImg);
        AddShadow(card, new Vector2(0f, -12f), new Color(0f, 0f, 0.02f, 0.5f));
        return dim;
    }

    private static GameObject Child(Transform parent, string name, int index)
    {
        var t = parent.Find(name);
        GameObject go;
        if (t == null)
        {
            go = new GameObject(name, typeof(RectTransform), typeof(CanvasRenderer));
            go.layer = parent.gameObject.layer;
            go.transform.SetParent(parent, false);
        }
        else go = t.gameObject;
        go.transform.SetSiblingIndex(index);
        return go;
    }

    /// <summary>名前を左に、つまみを右に、同じ高さに並べる</summary>
    private static void Row(GameObject panel, string label, string slider, float y)
    {
        var l = panel.transform.Find(label) as RectTransform;
        var s = panel.transform.Find(slider) as RectTransform;
        if (l != null)
        {
            l.anchorMin = l.anchorMax = new Vector2(0.5f, 0.5f);
            l.sizeDelta = new Vector2(220f, 44f);
            l.anchoredPosition = new Vector2(-160f, y);
            var tmp = l.GetComponent<TMP_Text>();
            if (tmp != null)
            {
                tmp.alignment = TextAlignmentOptions.MidlineLeft;
                tmp.enableWordWrapping = false;
                EditorUtility.SetDirty(tmp);
            }
        }
        if (s != null)
        {
            s.anchorMin = s.anchorMax = new Vector2(0.5f, 0.5f);
            s.sizeDelta = new Vector2(280f, 36f);
            s.anchoredPosition = new Vector2(130f, y);
        }
    }

    /// <summary>方眼と、周りを暗くする絵を、Canvas のいちばん後ろ（背景の板があればその上）に敷く</summary>
    private static void Backdrop(UnityEngine.SceneManagement.Scene scene)
    {
        var canvas = MainCanvas(scene);
        if (canvas == null) return;
        int at = 0;
        var bg = canvas.transform.Find("Background");
        if (bg != null) at = bg.GetSiblingIndex() + 1;

        var g = Child(canvas.transform, "BgGrid", at);
        Stretch((RectTransform)g.transform);
        var raw = g.GetComponent<RawImage>();
        if (raw == null) raw = g.AddComponent<RawImage>();
        raw.texture = grid;
        raw.color = new Color(0.66f, 0.72f, 1f, 0.055f);
        raw.raycastTarget = false;
        EditorUtility.SetDirty(raw);
        if (g.GetComponent<UiDrift>() == null) g.AddComponent<UiDrift>();

        var v = Child(canvas.transform, "BgVignette", at + 1);
        Stretch((RectTransform)v.transform);
        var vr = v.GetComponent<RawImage>();
        if (vr == null) vr = v.AddComponent<RawImage>();
        vr.texture = vignette;
        vr.color = new Color(0.01f, 0.012f, 0.04f, 0.75f);
        vr.raycastTarget = false;
        EditorUtility.SetDirty(vr);
    }

    private static void Stretch(RectTransform rt)
    {
        rt.anchorMin = Vector2.zero;
        rt.anchorMax = Vector2.one;
        rt.offsetMin = rt.offsetMax = Vector2.zero;
        rt.localScale = Vector3.one;
    }
}
