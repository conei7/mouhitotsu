using UnityEditor;
using UnityEngine;

/// <summary>
/// 面の演出の部品を組む（2026-12-22）。何度実行しても同じになる。
///   Resources/Atmosphere.prefab: 漂う粒・画面の端の暗がり・一瞬の光・重力の線。RuntimeMapLoader が面ごとに置く
///   Goal.prefab: 後ろの光（Glow）と、粒を吸い込む GoalAura
/// 絵は Assets/Sprites/Effects にある（Python の PIL で作った）。白い四角は Assets/Sprites/WhiteSquare.png
/// </summary>
public static class AtmosphereBuilder
{
    private const string Dir = "Assets/Sprites/Effects/";
    private const string AtmospherePath = "Assets/Resources/Atmosphere.prefab";
    private const string GoalPath = "Assets/Prefabs/Goal.prefab";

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
