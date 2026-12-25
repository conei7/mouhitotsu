using System.Collections.Generic;
using System.IO;
using UnityEditor;
using UnityEngine;

/// <summary>
/// 面の一覧（Resources/StageCatalog.asset）と Assets/Maps/catalog.json をそろえる。
/// ブラウザのエディタは catalog.json とマップのテキストを書き換える。それを取り込んでからビルドする
/// </summary>
public static class CatalogSync
{
    private const string AssetPath = "Assets/Resources/StageCatalog.asset";
    private const string MapsRoot = "Assets/Maps/";
    private const string JsonPath = MapsRoot + "catalog.json";

    [MenuItem("Mouhitotsu/面の一覧を JSON へ書き出す")]
    public static void Export()
    {
        var catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>(AssetPath);
        if (catalog == null) { Debug.LogError("StageCatalog.asset が無い"); return; }

        // 今の JSON にあるテーマは残す。アセットは持っていない
        var themes = new Dictionary<string, string>();
        var edited = new HashSet<string>();
        if (File.Exists(JsonPath))
        {
            CatalogJson old = JsonUtility.FromJson<CatalogJson>(File.ReadAllText(JsonPath));
            if (old != null && old.worlds != null)
                foreach (WorldJson w in old.worlds)
                    if (w.stages != null)
                        foreach (StageJson st in w.stages) { themes[st.id] = st.theme; if (st.edited) edited.Add(st.id); }
        }

        var data = new CatalogJson { worlds = new WorldJson[catalog.worlds.Length] };
        for (int w = 0; w < catalog.worlds.Length; w++)
        {
            StageCatalog.WorldEntry entry = catalog.worlds[w];
            var world = new WorldJson { name = entry.name, hub = Relative(entry.hubMap), stages = new StageJson[entry.stages.Length] };
            for (int i = 0; i < entry.stages.Length; i++)
            {
                StageData st = entry.stages[i];
                themes.TryGetValue(st.id, out string theme);
                world.stages[i] = new StageJson
                {
                    id = st.id, name = st.name, file = Relative(st.mapTextAsset), hint = st.hint ?? "",
                    hintAfterSwitch = st.hintAfterSwitch, hintUntilOverview = st.hintUntilOverview, theme = theme ?? "", edited = edited.Contains(st.id),
                };
            }
            data.worlds[w] = world;
        }
        File.WriteAllText(JsonPath, JsonUtility.ToJson(data, true).Replace("\r\n", "\n") + "\n");
        AssetDatabase.ImportAsset(JsonPath);
        Debug.Log("catalog.json を書き出した: " + data.worlds.Length + " ワールド");
    }

    [MenuItem("Mouhitotsu/面の一覧を JSON から取り込む")]
    public static void Import()
    {
        var catalog = AssetDatabase.LoadAssetAtPath<StageCatalog>(AssetPath);
        if (catalog == null || !File.Exists(JsonPath)) { Debug.LogError("StageCatalog.asset か catalog.json が無い"); return; }
        AssetDatabase.Refresh();
        CatalogJson data = JsonUtility.FromJson<CatalogJson>(File.ReadAllText(JsonPath));

        var worlds = new List<StageCatalog.WorldEntry>();
        int count = 0;
        foreach (WorldJson w in data.worlds)
        {
            var entry = new StageCatalog.WorldEntry { name = w.name, hubMap = Load(w.hub) };
            var stages = new List<StageData>();
            foreach (StageJson st in w.stages)
            {
                TextAsset map = Load(st.file);
                if (map == null) { Debug.LogError("マップが無い: " + st.file); return; }
                var stage = new StageData
                {
                    id = st.id, name = st.name, mapText = "", mapTextAsset = map, hint = st.hint,
                    hintAfterSwitch = st.hintAfterSwitch, hintUntilOverview = st.hintUntilOverview,
                };
                stages.Add(stage);
                count++;
            }
            entry.stages = stages.ToArray();
            worlds.Add(entry);
        }

        // Undo には残さない。残すと、後で EditMode テストを流したときの後始末で取り込む前に戻る（2026-12-26）
        catalog.worlds = worlds.ToArray();
        EditorUtility.SetDirty(catalog);
        AssetDatabase.SaveAssets();
        Debug.Log("catalog.json を取り込んだ: " + worlds.Count + " ワールド、" + count + " 面");
    }

    private static string Relative(TextAsset asset)
    {
        if (asset == null) return "";
        string path = AssetDatabase.GetAssetPath(asset);
        return path.StartsWith(MapsRoot) ? path.Substring(MapsRoot.Length) : path;
    }

    private static TextAsset Load(string file)
    {
        if (string.IsNullOrEmpty(file)) return null;
        string path = file.StartsWith("Assets/") ? file : MapsRoot + file;
        return AssetDatabase.LoadAssetAtPath<TextAsset>(path);
    }
}
