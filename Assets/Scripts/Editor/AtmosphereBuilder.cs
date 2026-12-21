using UnityEditor;
using UnityEditor.SceneManagement;
using UnityEngine;

/// <summary>
/// 面の演出の部品を組む（2026-12-22）。何度実行しても同じになる。
///   Resources/Atmosphere.prefab: 漂う粒・画面の端の暗がり・一瞬の光・重力の線。RuntimeMapLoader が面ごとに置く
///   Goal.prefab: 後ろの光（Glow）と、粒を吸い込む GoalAura
///   StageDoor.prefab: 扉の内側の塗り（Fill）と、まだクリアしていない扉の後ろの光（Glow）
///   TitleScene: 枠の中で落ちる顔を TitleMotif に渡す
/// 絵は Assets/Sprites/Effects にある（Python の PIL で作った）。白い四角は Assets/Sprites/WhiteSquare.png
/// </summary>
public static class AtmosphereBuilder
{
    private const string Dir = "Assets/Sprites/Effects/";
    private const string AtmospherePath = "Assets/Resources/Atmosphere.prefab";
    private const string GoalPath = "Assets/Prefabs/Goal.prefab";
    private const string DoorPath = "Assets/Prefabs/StageDoor.prefab";
    private const string TitleScenePath = "Assets/Scenes/TitleScene.unity";

    // 部屋の地（RoomBackdrop）は -10、壁は 0。粒は地の上・壁の下に出す
    private const int MoteOrder = -5;
    private const int StreakOrder = 14;
    private const int VignetteOrder = 900;
    private const int FlashOrder = 901;
    private const int GlowOrder = 2;

    [MenuItem("Mouhitotsu/演出の部品を作る")]
    public static void Build()
    {
        Sprite dot = ImportSprite(Dir + "SoftDot.png", 64);
        Sprite vig = ImportSprite(Dir + "Vignette.png", 256);
        Sprite white = AssetDatabase.LoadAssetAtPath<Sprite>("Assets/Sprites/WhiteSquare.png");

        BuildAtmosphere(dot, vig, white);
        BuildGoal(dot);
        BuildDoor(dot, ImportSprite(Dir + "DoorFill.png", 256));
        WireTitle();
        AssetDatabase.SaveAssets();
        Debug.Log("演出の部品を作った: " + AtmospherePath + " と " + GoalPath);
    }

    private static Sprite ImportSprite(string path, int pixelsPerUnit)
    {
        var importer = (TextureImporter)AssetImporter.GetAtPath(path);
        importer.textureType = TextureImporterType.Sprite;
        importer.spriteImportMode = SpriteImportMode.Single;
        importer.spritePixelsPerUnit = pixelsPerUnit;
        importer.alphaIsTransparency = true;
        importer.mipmapEnabled = false;
        importer.filterMode = FilterMode.Bilinear;
        importer.wrapMode = TextureWrapMode.Clamp;
        importer.textureCompression = TextureImporterCompression.Uncompressed;
        importer.SaveAndReimport();
        return AssetDatabase.LoadAssetAtPath<Sprite>(path);
    }

    private static SpriteRenderer Child(Transform parent, string name, Sprite sprite, int order, Color color)
    {
        var go = new GameObject(name);
        go.transform.SetParent(parent, false);
        var r = go.AddComponent<SpriteRenderer>();
        r.sprite = sprite;
        r.sortingOrder = order;
        r.color = color;
        return r;
    }

    private static void BuildAtmosphere(Sprite dot, Sprite vig, Sprite white)
    {
        var root = new GameObject("Atmosphere");
        var atmosphere = root.AddComponent<Atmosphere>();
        SpriteRenderer mote = Child(root.transform, "Mote", dot, MoteOrder, Color.white);
        SpriteRenderer streak = Child(root.transform, "Streak", white, StreakOrder, Color.white);
        SpriteRenderer vignette = Child(root.transform, "Vignette", vig, VignetteOrder, Color.black);
        SpriteRenderer flash = Child(root.transform, "Flash", white, FlashOrder, Color.clear);
        mote.gameObject.SetActive(false);
        streak.gameObject.SetActive(false);

        var so = new SerializedObject(atmosphere);
        so.FindProperty("moteTemplate").objectReferenceValue = mote;
        so.FindProperty("streakTemplate").objectReferenceValue = streak;
        so.FindProperty("vignette").objectReferenceValue = vignette;
        so.FindProperty("flash").objectReferenceValue = flash;
        so.ApplyModifiedPropertiesWithoutUndo();

        // 前に作ったものがあれば、調整した値を引き継ぐ
        var old = AssetDatabase.LoadAssetAtPath<Atmosphere>(AtmospherePath);
        if (old != null) CopyValues(old, atmosphere);

        PrefabUtility.SaveAsPrefabAsset(root, AtmospherePath);
        Object.DestroyImmediate(root);
    }

    private static void CopyValues(Atmosphere from, Atmosphere to)
    {
        var src = new SerializedObject(from);
        var dst = new SerializedObject(to);
        SerializedProperty p = src.GetIterator();
        bool enter = true;
        while (p.NextVisible(enter))
        {
            enter = false;
            if (p.propertyType == SerializedPropertyType.ObjectReference || p.name == "m_Script") continue;
            dst.CopyFromSerializedProperty(p);
        }
        dst.ApplyModifiedPropertiesWithoutUndo();
    }

    private static void BuildDoor(Sprite dot, Sprite doorFill)
    {
        GameObject door = PrefabUtility.LoadPrefabContents(DoorPath);
        try
        {
            Transform frameT = door.transform.Find("Frame");
            SpriteRenderer fill = FindOrAdd(door.transform, "Fill", doorFill, 1);
            SpriteRenderer glow = FindOrAdd(door.transform, "Glow", dot, 1);
            if (frameT != null)
            {
                // 塗りは枠と同じ位置・大きさ・向き
                fill.transform.localPosition = frameT.localPosition;
                fill.transform.localRotation = frameT.localRotation;
                fill.transform.localScale = frameT.localScale;
            }
            fill.transform.SetSiblingIndex(frameT != null ? frameT.GetSiblingIndex() : 0);
            glow.transform.localPosition = frameT != null ? frameT.localPosition : Vector3.zero;
            glow.transform.localScale = new Vector3(2.4f, 2.4f, 1f);
            glow.transform.SetAsFirstSibling();
            glow.sortingOrder = -4;   // 壁（0）の後ろ。部屋の中だけに光が見える
            glow.color = Color.clear;

            var so = new SerializedObject(door.GetComponent<StageDoor>());
            so.FindProperty("fill").objectReferenceValue = fill;
            so.FindProperty("glow").objectReferenceValue = glow;
            so.ApplyModifiedPropertiesWithoutUndo();
            PrefabUtility.SaveAsPrefabAsset(door, DoorPath);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(door);
        }
    }

    private static SpriteRenderer FindOrAdd(Transform parent, string name, Sprite sprite, int order)
    {
        Transform t = parent.Find(name);
        SpriteRenderer r = t != null ? t.GetComponent<SpriteRenderer>() : null;
        if (r == null) r = Child(parent, name, sprite, order, Color.clear);
        r.sprite = sprite;
        r.sortingOrder = order;
        return r;
    }

    private static void WireTitle()
    {
        var scene = EditorSceneManager.GetActiveScene();
        bool opened = scene.path != TitleScenePath;
        if (opened)
        {
            if (!EditorSceneManager.SaveCurrentModifiedScenesIfUserWantsTo()) return;
            scene = EditorSceneManager.OpenScene(TitleScenePath);
        }
        TitleMotif motif = Object.FindObjectOfType<TitleMotif>();
        GameObject face = GameObject.Find("Canvas/MotifFace");
        if (motif == null || face == null) return;
        var so = new SerializedObject(motif);
        so.FindProperty("face").objectReferenceValue = face.GetComponent<RectTransform>();
        so.ApplyModifiedPropertiesWithoutUndo();
        EditorSceneManager.MarkSceneDirty(scene);
        EditorSceneManager.SaveScene(scene);
    }

    private static void BuildGoal(Sprite dot)
    {
        GameObject goal = PrefabUtility.LoadPrefabContents(GoalPath);
        try
        {
            Transform glowT = goal.transform.Find("Glow");
            SpriteRenderer glow = glowT != null ? glowT.GetComponent<SpriteRenderer>() : null;
            if (glow == null) glow = Child(goal.transform, "Glow", dot, GlowOrder, Color.clear);
            glow.sprite = dot;
            glow.sortingOrder = GlowOrder;
            // 光の大きさは 2.6 マス。ゴールの大きさに関わらずそろえる
            Vector3 s = goal.transform.lossyScale;
            glow.transform.localScale = new Vector3(2.6f / Mathf.Max(0.01f, s.x), 2.6f / Mathf.Max(0.01f, s.y), 1f);

            GoalAura aura = goal.GetComponent<GoalAura>();
            if (aura == null) aura = goal.AddComponent<GoalAura>();
            var so = new SerializedObject(aura);
            so.FindProperty("glow").objectReferenceValue = glow;
            so.ApplyModifiedPropertiesWithoutUndo();

            PrefabUtility.SaveAsPrefabAsset(goal, GoalPath);
        }
        finally
        {
            PrefabUtility.UnloadPrefabContents(goal);
        }
    }
}
