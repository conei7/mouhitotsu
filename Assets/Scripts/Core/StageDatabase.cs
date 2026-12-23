using UnityEngine;
using System.Collections.Generic;
using System.Linq;
using System.Text.RegularExpressions;

/// <summary>
/// ステージデータベース - 組み込み＆ユーザーステージ管理
/// </summary>
public class StageDatabase : MonoBehaviour
{
    public static StageDatabase Instance { get; private set; }

    private const string USER_STAGES_KEY = "UserStages";
    private const string BUILTIN_STAGES_RESOURCE = "BuiltInStages";
    private const string STAGE_CATALOG_RESOURCE = "StageCatalog";

    [Header("組み込みステージ（インスペクターから直接追加可能）")]
    [SerializeField] private StageData[] inspectorBuiltInStages = new StageData[0];

    private List<StageData> builtInStages = new List<StageData>();
    private List<StageData> userStages = new List<StageData>();

    private void Awake()
    {
        if (Instance != null && Instance != this)
        {
            Destroy(gameObject);
            return;
        }
        Instance = this;
        DontDestroyOnLoad(gameObject);

        LoadBuiltInStages();
        LoadUserStages();
    }

    /// <summary>
    /// 組み込みステージを読み込み
    /// 一覧データ（StageCatalog）のステージを先に、インスペクターに設定された以前のステージをその後ろに並べる。
    /// どちらも無ければ Resources の JSON を使用
    /// </summary>
    private void LoadBuiltInStages()
    {
        var combined = new List<StageData>();

        StageCatalog catalog = Resources.Load<StageCatalog>(STAGE_CATALOG_RESOURCE);
        worlds.Clear();
        if (catalog != null)
        {
            if (catalog.worlds != null && catalog.worlds.Length > 0)
            {
                foreach (var entry in catalog.worlds) worlds.Add(entry);
            }
            else if (catalog.stages != null && catalog.stages.Length > 0)
            {
                // ワールドに分ける前のデータ。全部をワールド1として読む
                worlds.Add(new StageCatalog.WorldEntry { name = catalog.hubName, hubMap = catalog.hubMap, stages = catalog.stages });
            }

        }

        CombineWorlds(combined);

        if (inspectorBuiltInStages != null)
        {
            for (int i = 0; i < inspectorBuiltInStages.Length; i++)
            {
                var stage = inspectorBuiltInStages[i];
                if (stage == null) continue;
                // 以前のステージは ID を元の並び順のまま保つ
                if (string.IsNullOrEmpty(stage.id)) stage.id = $"stage_{i + 1:000}";
                combined.Add(stage);
            }
        }

        if (combined.Count > 0)
        {
            builtInStages = combined;
            for (int i = 0; i < builtInStages.Count; i++)
            {
                builtInStages[i].isBuiltIn = true;
                builtInStages[i].stageNumber = i + 1;
            }
            Debug.Log($"Loaded {builtInStages.Count} built-in stages");
            return;
        }

        // インスペクターに設定がなければ Resources の JSON を読み込む
        TextAsset jsonAsset = Resources.Load<TextAsset>(BUILTIN_STAGES_RESOURCE);
        if (jsonAsset != null)
        {
            try
            {
                StageDataList list = JsonUtility.FromJson<StageDataList>(jsonAsset.text);
                if (list?.stages != null)
                {
                    builtInStages = new List<StageData>(list.stages);
                    foreach (var stage in builtInStages)
                    {
                        stage.isBuiltIn = true;
                    }
                    Debug.Log($"Loaded {builtInStages.Count} built-in stages from JSON");
                }
            }
            catch (System.Exception e)
            {
                Debug.LogError($"Failed to load built-in stages: {e.Message}");
            }
        }
        else
        {
            Debug.LogWarning("Built-in stages file not found. Creating default stages.");
            CreateDefaultBuiltInStages();
        }
    }

    private readonly List<StageCatalog.WorldEntry> worlds = new List<StageCatalog.WorldEntry>();

    /// <summary>worlds の面を、遊ぶ順に1本の並びへ足す</summary>
    private void CombineWorlds(List<StageData> combined)
    {
        for (int w = 0; w < worlds.Count; w++)
        {
            if (worlds[w].stages == null) continue;
            foreach (var stage in worlds[w].stages)
            {
                if (stage == null) continue;
                StageData copy = stage.Clone();
                copy.world = w + 1;
                combined.Add(copy);
            }
        }
        CatalogStageCount = combined.Count;
    }

    /// <summary>
    /// 面の一覧を JSON から入れ替える。ブラウザのエディタで直した面を、ビルドし直さずに遊ぶために使う。
    /// 以前のステージ（インスペクターのもの）は外れる。入れ替えられたら true
    /// </summary>
    public bool ApplyCatalogJson(string json)
    {
        CatalogJson data;
        try { data = JsonUtility.FromJson<CatalogJson>(json); }
        catch (System.Exception e) { Debug.LogError("ApplyCatalogJson: " + e.Message); return false; }
        if (data == null || data.worlds == null || data.worlds.Length == 0) return false;

        worlds.Clear();
        foreach (WorldJson w in data.worlds)
        {
            var entry = new StageCatalog.WorldEntry { name = w.name };
            if (!string.IsNullOrEmpty(w.hubMap)) entry.hubMap = new TextAsset(w.hubMap);
            var list = new List<StageData>();
            if (w.stages != null)
            {
                foreach (StageJson st in w.stages)
                {
                    if (st == null || string.IsNullOrEmpty(st.map)) continue;
                    StageData stage = StageData.Create(st.id, st.name, st.map, true);
                    stage.hint = st.hint;
                    stage.hintAfterSwitch = st.hintAfterSwitch;
                    stage.hintUntilOverview = st.hintUntilOverview;
                    list.Add(stage);
                }
            }
            entry.stages = list.ToArray();
            worlds.Add(entry);
        }

        var combined = new List<StageData>();
        CombineWorlds(combined);
        builtInStages = combined;
        for (int i = 0; i < builtInStages.Count; i++)
        {
            builtInStages[i].isBuiltIn = true;
            builtInStages[i].stageNumber = i + 1;
        }
        Debug.Log($"Applied catalog: {worlds.Count} worlds, {builtInStages.Count} stages");
        return true;
    }

    /// <summary>ワールドの数</summary>
    public int WorldCount => worlds.Count;

    /// <summary>
    /// そのワールドの面を、遊ぶ順に返す
    /// </summary>
    public List<StageData> GetWorldStages(int world)
    {
        return builtInStages.Where(s => s.world == world).OrderBy(s => s.stageNumber).ToList();
    }

    /// <summary>
    /// マップ部屋の扉（D）の数。部屋が無ければ -1。
    /// 扉は面へ前から順に割り当てる。扉より後ろの面は、作者が残すかを決める前の候補で、ブラウザのエディタから遊ぶ
    /// </summary>
    public int GetDoorCount(int world)
    {
        if (world < 1 || world > worlds.Count || worlds[world - 1].hubMap == null) return -1;
        return worlds[world - 1].hubMap.text.Count(c => c == 'D');
    }

    /// <summary>
    /// 扉のある面を、遊ぶ順に返す。次のワールドへの関所と、クリアや星の数はこの面だけで数える
    /// </summary>
    public List<StageData> GetDoorStages(int world)
    {
        List<StageData> stages = GetWorldStages(world);
        int doors = GetDoorCount(world);
        return doors >= 0 && doors < stages.Count ? stages.GetRange(0, doors) : stages;
    }

    /// <summary>
    /// その面にマップ部屋の扉があるか。ワールドに入っていない面（以前のステージ）は true
    /// </summary>
    public bool HasDoor(StageData stage)
    {
        if (stage == null || stage.isHub || stage.world < 1) return true;
        int doors = GetDoorCount(stage.world);
        return doors < 0 || GetWorldStages(stage.world).FindIndex(s => s.id == stage.id) < doors;
    }

    /// <summary>
    /// 本体の面か。クリアや星の数はこの面だけで数える。
    /// マップ部屋の無いワールド（AI の案を並べた所）は、一覧からしか入れないので数えない
    /// </summary>
    public bool IsMainStage(StageData stage)
    {
        return stage != null && !stage.isHub && stage.world >= 1
            && GetHubStage(stage.world) != null && HasDoor(stage);
    }

    /// <summary>
    /// ワールドの名前。無ければ空
    /// </summary>
    public string GetWorldName(int world)
    {
        return world >= 1 && world <= worlds.Count ? worlds[world - 1].name : "";
    }

    /// <summary>
    /// 画面に出すワールドの番号。名前の終わりの数字（「ワールド4」なら 4）。数字が無ければ並び順
    /// </summary>
    public int GetWorldNumber(int world)
    {
        Match match = Regex.Match(GetWorldName(world) ?? "", @"(\d+)\s*$");
        return match.Success ? int.Parse(match.Groups[1].Value) : world;
    }

    /// <summary>
    /// 画面に出す面の番号（「4-1」）。面の名前は出さない。マップ部屋は「World 4」。
    /// 一覧に無い面（エディタで試しに遊ぶ面など）は名前のまま
    /// </summary>
    public string GetStageCode(StageData stage)
    {
        if (stage == null) return "";
        if (stage.world < 1 || stage.world > worlds.Count) return stage.name;
        if (stage.isHub) return UiText.World(GetWorldNumber(stage.world));
        int index = GetWorldStages(stage.world).FindIndex(s => s.id == stage.id);
        return index >= 0 ? $"{GetWorldNumber(stage.world)}-{index + 1}" : stage.name;
    }

    /// <summary>
    /// 一覧データ（StageCatalog）から読んだ面の数。マップ部屋の扉はこの面に割り当てる
    /// </summary>
    public int CatalogStageCount { get; private set; }

    /// <summary>
    /// マップ部屋のステージデータ。マップが設定されていなければ null
    /// </summary>
    public StageData GetHubStage(int world)
    {
        if (world < 1 || world > worlds.Count || worlds[world - 1].hubMap == null) return null;
        return new StageData
        {
            id = "hub_" + world,
            name = worlds[world - 1].name,
            mapText = "",
            mapTextAsset = worlds[world - 1].hubMap,
            isBuiltIn = false,
            isHub = true,
            world = world,
            cameraSize = 0f,
        };
    }

    /// <summary>
    /// デフォルトの組み込みステージを作成
    /// </summary>
    private void CreateDefaultBuiltInStages()
    {
        builtInStages = new List<StageData>
        {
            StageData.Create("stage_001", "Stage 1", @"####################
#                  #
#                  #
#        #        G#
#                ###
#                  #
#                  #
#       ###        #
#S      ###        #
#     > ###    ^   #
####################", true, 1),

            StageData.Create("stage_002", "Stage 2", @"#########################
#                       #
#                    G  #
#                   ### #
#                       #
#                       #
#        ###            #
#        ###       ###  #
#                       #
#   <            >      #
#  ###          ###     #
#                       #
#      ^    ^    ^      #
# S   ###  ###  ###     #
#########################", true, 2)
        };
    }

    /// <summary>
    /// ユーザーステージをPlayerPrefsから読み込み
    /// </summary>
    private void LoadUserStages()
    {
        if (PlayerPrefs.HasKey(USER_STAGES_KEY))
        {
            try
            {
                string json = PlayerPrefs.GetString(USER_STAGES_KEY);
                StageDataList list = JsonUtility.FromJson<StageDataList>(json);
                if (list?.stages != null)
                {
                    userStages = new List<StageData>(list.stages);
                    Debug.Log($"Loaded {userStages.Count} user stages");
                }
            }
            catch (System.Exception e)
            {
                Debug.LogError($"Failed to load user stages: {e.Message}");
                userStages = new List<StageData>();
            }
        }
    }

    /// <summary>
    /// ユーザーステージをPlayerPrefsに保存
    /// </summary>
    private void SaveUserStages()
    {
        StageDataList list = new StageDataList { stages = userStages.ToArray() };
        string json = JsonUtility.ToJson(list, true);
        PlayerPrefs.SetString(USER_STAGES_KEY, json);
        PlayerPrefs.Save();
    }

    /// <summary>
    /// 全ステージを取得（組み込み + ユーザー）
    /// </summary>
    public List<StageData> GetAllStages()
    {
        var all = new List<StageData>();
        all.AddRange(builtInStages.OrderBy(s => s.stageNumber));
        all.AddRange(userStages.OrderByDescending(s => s.createdAt));
        return all;
    }

    /// <summary>
    /// 組み込みステージのみ取得
    /// </summary>
    public List<StageData> GetBuiltInStages()
    {
        return builtInStages.OrderBy(s => s.stageNumber).ToList();
    }

    /// <summary>
    /// ユーザーステージのみ取得
    /// </summary>
    public List<StageData> GetUserStages()
    {
        return userStages.OrderByDescending(s => s.createdAt).ToList();
    }

    /// <summary>
    /// IDでステージを取得
    /// </summary>
    public StageData GetStage(string id)
    {
        var stage = builtInStages.FirstOrDefault(s => s.id == id);
        if (stage != null) return stage;

        return userStages.FirstOrDefault(s => s.id == id);
    }

    /// <summary>
    /// 次のステージを取得（組み込みステージのみ）
    /// </summary>
    public StageData GetNextBuiltInStage(string currentId)
    {
        var current = builtInStages.FirstOrDefault(s => s.id == currentId);
        if (current == null) return null;

        // ワールドの最後の面で止める。次のワールドへは、マップ部屋の扉から進む
        if (current.world > 0)
        {
            return builtInStages
                .Where(s => s.world == current.world)
                .OrderBy(s => s.stageNumber)
                .FirstOrDefault(s => s.stageNumber > current.stageNumber);
        }

        return builtInStages
            .OrderBy(s => s.stageNumber)
            .FirstOrDefault(s => s.stageNumber > current.stageNumber);
    }

    /// <summary>
    /// ユーザーステージを保存（新規または更新）
    /// </summary>
    public void SaveUserStage(StageData stage)
    {
        stage.isBuiltIn = false;
        stage.mapText = MapTextCodec.EncodeIfSmaller(MapTextCodec.DecodeIfNeeded(stage.mapText));

        int index = userStages.FindIndex(s => s.id == stage.id);
        if (index >= 0)
        {
            userStages[index] = stage;
        }
        else
        {
            userStages.Add(stage);
        }

        SaveUserStages();
    }

    /// <summary>
    /// ユーザーステージを削除
    /// </summary>
    public void DeleteUserStage(string id)
    {
        userStages.RemoveAll(s => s.id == id);
        SaveUserStages();
    }

    /// <summary>
    /// 組み込みステージ数を取得
    /// </summary>
    public int BuiltInStageCount => builtInStages.Count;

    /// <summary>
    /// ユーザーステージ数を取得
    /// </summary>
    public int UserStageCount => userStages.Count;
}
