using UnityEngine;
using System.Collections.Generic;

/// <summary>
/// 動的マップ読み込み - GameSceneでステージを動的に生成
/// </summary>
public class RuntimeMapLoader : MonoBehaviour
{
    public static RuntimeMapLoader Instance { get; private set; }

    [Header("Required References")]
    [Tooltip("マップ設定（プレハブ等）")]
    public MapSettings mapSettings;

    [Header("Camera Settings")]
    [Tooltip("メインカメラ（自動でサイズ・位置を調整）")]
    public Camera mainCamera;

    [Tooltip("カメラの余白")]
    public float cameraPadding = 1f;

    [Tooltip("部屋全体を映すモードにする上限。45°傾けたときに必要な大きさがこれ以下なら全体を映す")]
    public float maxRoomCameraSize = 14f;

    [Tooltip("部屋全体が入らないステージでプレイヤーを追うときの大きさ")]
    public float followCameraSize = 7f;

    [Header("Generated Objects Container")]
    private Transform objectsContainer;

    // 今読み込んでいるマップの壁のマス
    private HashSet<Vector2Int> currentSolidCells = new HashSet<Vector2Int>();

    [Header("Runtime State")]
    [SerializeField] private bool isLoaded = false;
    [SerializeField] private string currentStageId;

    public bool IsLoaded => isLoaded;
    public string CurrentStageId => currentStageId;

    private void Awake()
    {
        if (Instance != null && Instance != this)
        {
            Destroy(gameObject);
            return;
        }
        Instance = this;
    }

    private void Start()
    {
        // シーン開始時に StageManager から現在のステージをロード
        if (StageManager.CurrentStageData != null)
        {
            LoadStage(StageManager.CurrentStageData);
        }
        else if (!string.IsNullOrEmpty(StageManager.CurrentStageId))
        {
            LoadStage(StageManager.CurrentStageId);
        }
        else
        {
            Debug.LogWarning("No stage data set. Loading first built-in stage.");
            // デフォルトでステージ1をロード
            if (StageDatabase.Instance != null)
            {
                var stages = StageDatabase.Instance.GetBuiltInStages();
                if (stages.Count > 0)
                {
                    LoadStage(stages[0]);
                }
            }
        }
    }

    /// <summary>
    /// ステージIDでロード
    /// </summary>
    public void LoadStage(string stageId)
    {
        if (StageDatabase.Instance == null)
        {
            Debug.LogError("StageDatabase not found");
            return;
        }

        StageData stageData = StageDatabase.Instance.GetStage(stageId);
        if (stageData == null)
        {
            Debug.LogError($"Stage not found: {stageId}");
            return;
        }

        LoadStage(stageData);
    }

    /// <summary>
    /// ステージデータでロード
    /// </summary>
    public void LoadStage(StageData stageData)
    {
        if (stageData == null)
        {
            Debug.LogError("StageData is null");
            return;
        }

        if (mapSettings == null)
        {
            Debug.LogError("MapSettings が設定されていません");
            return;
        }

        // バリデーション
        if (!stageData.Validate(out string error))
        {
            Debug.LogError($"マップエラー: {error}");
            return;
        }

        if (!mapSettings.Validate(out var settingsErrors))
        {
            foreach (var err in settingsErrors)
            {
                Debug.LogError($"設定エラー: {err}");
            }
            return;
        }

        // 既存のマップを削除
        UnloadCurrentStage();

        // 現在のステージ情報を保存
        currentStageId = stageData.id;
        if (!stageData.isHub) StageManager.CurrentStageId = stageData.id;
        StageManager.CurrentStageData = stageData;
        StageManager.LastPlayedScene = UnityEngine.SceneManagement.SceneManager.GetActiveScene().name;

        // コンテナ作成
        GameObject container = new GameObject("GeneratedMap");
        objectsContainer = container.transform;

        // マップ生成
        GenerateMap(stageData);

        // カメラ設定
        SetupCamera(stageData);

        isLoaded = true;
        Debug.Log($"Loaded stage: {stageData.name} ({stageData.id})");
    }

    /// <summary>
    /// マップを生成
    /// </summary>
    private void GenerateMap(StageData stageData)
    {
        char[,] map = stageData.GetMapArray();
        float gridSize = mapSettings.gridSize;
        int width = stageData.Width;
        int height = stageData.Height;

        // 壁用の親オブジェクト（CompositeCollider2Dで継ぎ目をなくす）
        GameObject wallContainer = new GameObject("Walls");
        wallContainer.transform.SetParent(objectsContainer);
        wallContainer.layer = LayerMask.NameToLayer("Ground");

        var wallRb = wallContainer.AddComponent<Rigidbody2D>();
        wallRb.bodyType = RigidbodyType2D.Static;

        var composite = wallContainer.AddComponent<CompositeCollider2D>();
        composite.geometryType = CompositeCollider2D.GeometryType.Polygons;

        // 切替壁用のCompositeCollider2Dコンテナ（チャンネル別）
        Dictionary<int, GameObject> toggleWallContainers = new Dictionary<int, GameObject>();

        // 壁のマス（乗れる面のふちを光らせるのに使う）
        var solidCells = new HashSet<Vector2Int>();

        // 取らなくてもよい星（*）。数え直してから置く
        StarPickup.ResetCount();
        GameObject starPrefab = Resources.Load<GameObject>("StarPickup");

        // 一方通行の足場（T U [ ]）。上向きのプレハブを回して、立てる面の向きに合わせる
        GameObject oneWayPrefab = Resources.Load<GameObject>("OneWayBlock");

        for (int x = 0; x < width; x++)
        {
            for (int y = 0; y < height; y++)
            {
                char symbol = map[x, y];
                if (symbol == '*')
                {
                    if (starPrefab != null && !stageData.isHub)
                        Instantiate(starPrefab, new Vector3(x * gridSize, y * gridSize, 0), Quaternion.identity, objectsContainer).name = $"Star_{x}_{y}";
                    continue;
                }
                if (OneWay.TryGetFace(symbol, out Vector2 oneWayFace))
                {
                    if (oneWayPrefab != null)
                    {
                        Quaternion turn = Quaternion.Euler(0f, 0f, Vector2.SignedAngle(Vector2.up, oneWayFace));
                        Instantiate(oneWayPrefab, new Vector3(x * gridSize, y * gridSize, 0), turn, objectsContainer).name = $"OneWay_{x}_{y}";
                    }
                    continue;
                }
                GameObject prefab = mapSettings.GetPrefab(symbol);

                if (prefab != null)
                {
                    Vector3 position = new Vector3(x * gridSize, y * gridSize, 0);

                    // 壁は専用コンテナに入れる
                    Transform parent = objectsContainer;
                    if (symbol == '#')
                    {
                        parent = wallContainer.transform;
                        solidCells.Add(new Vector2Int(x, y));
                    }
                    else if (MapSettings.IsToggleableWall(symbol))
                    {
                        int channelId = MapSettings.GetChannelId(symbol);
                        if (!toggleWallContainers.ContainsKey(channelId))
                        {
                            // チャンネル別のコンテナを作成
                            GameObject toggleContainer = new GameObject($"ToggleableWalls_CH{channelId}");
                            toggleContainer.transform.SetParent(objectsContainer);
                            toggleContainer.layer = LayerMask.NameToLayer("Ground");

                            var rb = toggleContainer.AddComponent<Rigidbody2D>();
                            rb.bodyType = RigidbodyType2D.Static;

                            var comp = toggleContainer.AddComponent<CompositeCollider2D>();
                            comp.geometryType = CompositeCollider2D.GeometryType.Polygons;
                            comp.enabled = false; // 初期化まで無効化

                            // ToggleableWallGroupを追加
                            var group = toggleContainer.AddComponent<ToggleableWallGroup>();

                            toggleWallContainers[channelId] = toggleContainer;
                        }
                        parent = toggleWallContainers[channelId].transform;
                    }

                    GameObject obj = Instantiate(prefab, position, Quaternion.identity, parent);
                    obj.name = $"{MapSettings.GetSymbolDescription(symbol)}_{x}_{y}";

                    if (symbol == 'N' || symbol == 'P')
                    {
                        var linkDoor = obj.GetComponent<StageDoor>();
                        if (linkDoor != null) linkDoor.LinkDelta = symbol == 'N' ? 1 : -1;
                    }

                    // 壁のコライダーをCompositeに使用
                    if (symbol == '#')
                    {
                        var boxCollider = obj.GetComponent<BoxCollider2D>();
                        if (boxCollider != null)
                        {
                            boxCollider.usedByComposite = true;
                        }
                    }

                    // ボタン（0-9）のチャンネルID設定
                    if (MapSettings.IsWallButton(symbol))
                    {
                        var wallButton = obj.GetComponent<WallButton>();
                        if (wallButton != null)
                        {
                            wallButton.SetChannelId(MapSettings.GetChannelId(symbol));
                        }
                    }

                    // 切替壁（a-j, k-t）のチャンネルID・初期状態設定
                    if (MapSettings.IsToggleableWall(symbol))
                    {
                        var toggleableWall = obj.GetComponent<ToggleableWall>();
                        if (toggleableWall != null)
                        {
                            toggleableWall.SetChannelId(MapSettings.GetChannelId(symbol));

                            // 初期状態を設定（k-t は初期OFF）
                            bool initiallyOff = MapSettings.IsToggleableWallInitiallyOff(symbol);
                            toggleableWall.SetInitialState(!initiallyOff);
                        }

                        // コライダーをCompositeに使用
                        var boxCollider = obj.GetComponent<BoxCollider2D>();
                        if (boxCollider != null)
                        {
                            boxCollider.usedByComposite = true;
                        }

                        obj.layer = LayerMask.NameToLayer("Ground");
                    }
                }
            }
        }

        currentSolidCells = solidCells;
        SurfaceHighlighter.Create(objectsContainer, solidCells, gridSize, Vector2.zero);

        // 背景のマス目。距離をマスで数えられるようにする
        GameObject backdropPrefab = Resources.Load<GameObject>("RoomBackdrop");
        if (backdropPrefab != null)
        {
            GameObject backdrop = Instantiate(backdropPrefab, objectsContainer);
            backdrop.transform.position = new Vector3((width - 1) * gridSize * 0.5f, (height - 1) * gridSize * 0.5f, 0f);
            var backdropRenderer = backdrop.GetComponent<SpriteRenderer>();
            if (backdropRenderer != null) backdropRenderer.size = new Vector2(width * gridSize, height * gridSize);
        }

        // 切替壁グループを一括初期化
        foreach (var container in toggleWallContainers.Values)
        {
            var group = container.GetComponent<ToggleableWallGroup>();
            if (group != null)
            {
                group.InitializeFromChildren();
            }
        }

        if (stageData.isHub)
        {
            SetupDoors(stageData);
            // 面から同じ扉へ戻ってきたなら、入る前の仕掛けの状態に戻す
            HubMemory.Restore(objectsContainer, stageData.world > 0 ? stageData.world : StageManager.CurrentWorld, StageManager.HubReturnStage);
        }
    }

    /// <summary>
    /// 扉を付ける面の向きを探す。床 → 天井 → 左の壁 → 右の壁の順で、隣が壁になっている向きを返す
    /// </summary>
    private Vector2 FindDoorBase(Vector3 worldPosition, out Vector2 openDirection)
    {
        float gridSize = mapSettings.gridSize;
        var cell = new Vector2Int(Mathf.RoundToInt(worldPosition.x / gridSize), Mathf.RoundToInt(worldPosition.y / gridSize));
        Vector2Int[] order = { Vector2Int.down, Vector2Int.up, Vector2Int.left, Vector2Int.right };
        Vector2 baseDirection = Vector2.zero;
        openDirection = Vector2.zero;
        foreach (Vector2Int dir in order)
        {
            if (!currentSolidCells.Contains(cell + dir)) continue;
            if (baseDirection == Vector2.zero) baseDirection = dir;
            openDirection -= (Vector2)dir;      // 壁のある側の反対を足していくと、壁のない側が残る
        }
        return baseDirection == Vector2.zero ? Vector2.down : baseDirection;
    }

    /// <summary>
    /// マップ部屋の扉に面を割り当てる。下の段の左から順に 1, 2, 3...
    /// 戻ってきたときは、直前に遊んだ面の扉の前に立たせる
    /// </summary>
    private void SetupDoors(StageData hubData)
    {
        StageDatabase database = StageDatabase.Instance;
        int world = hubData != null && hubData.world > 0 ? hubData.world : StageManager.CurrentWorld;
        List<StageData> stages = database != null ? database.GetWorldStages(world) : new List<StageData>();

        // クリアして戻ってきたところなら、その面の扉に印を付け、開いた扉を見せる
        StageData justCleared = StageManager.JustClearedStage > 0
            ? stages.Find(s => s.stageNumber == StageManager.JustClearedStage)
            : null;
        bool firstTime = justCleared != null && StageManager.JustClearedFirstTime;
        StageManager.JustClearedStage = 0;
        StageManager.JustClearedFirstTime = false;
        const float unlockDelay = 0.95f;

        var doors = new List<StageDoor>();
        foreach (StageDoor door in objectsContainer.GetComponentsInChildren<StageDoor>())
        {
            if (door.LinkDelta == 0)
            {
                doors.Add(door);
                continue;
            }

            // 別のワールドへの扉。行き先が無ければ消す
            int target = world + door.LinkDelta;
            bool exists = database != null && database.GetHubStage(target) != null;
            if (!exists)
            {
                door.gameObject.SetActive(false);
                continue;
            }
            door.SetupWorldLink(target, UiText.World(database.GetWorldNumber(target)));
            door.AttachTo(FindDoorBase(door.transform.position, out Vector2 linkOpen), linkOpen);

            // 次のワールドへの扉は、面の扉の続きとして数える。前のワールドへの扉はいつでも開いている
            if (door.LinkDelta > 0) ApplyDoorState(door, stages, stages.Count, justCleared, firstTime, unlockDelay);
        }
        doors.Sort((a, b) =>
        {
            int byY = a.transform.position.y.CompareTo(b.transform.position.y);
            return byY != 0 ? byY : a.transform.position.x.CompareTo(b.transform.position.x);
        });

        int count = stages.Count;

        for (int i = 0; i < doors.Count; i++)
        {
            if (i >= count || i >= stages.Count)
            {
                doors[i].gameObject.SetActive(false);
                continue;
            }

            StageData stage = stages[i];
            doors[i].Setup(stage, StageManager.IsCleared(stage));
            Vector2 baseDirection = FindDoorBase(doors[i].transform.position, out Vector2 openDirection);
            doors[i].AttachTo(baseDirection, openDirection);
            ApplyDoorState(doors[i], stages, i, justCleared, firstTime, unlockDelay);
            if (stage == justCleared) doors[i].PlayCleared(firstTime);

            if (stage.stageNumber == StageManager.HubReturnStage)
            {
                var player = objectsContainer.GetComponentInChildren<CharacterBase>();
                if (player != null) player.transform.position = doors[i].transform.position;
            }
        }
    }

    /// <summary>
    /// 扉を閉じるか決める。いまのクリアで開いた扉は、閉じた姿から開く演出にする
    /// </summary>
    private static void ApplyDoorState(StageDoor door, List<StageData> stages, int index, StageData justCleared,
        bool firstTime, float unlockDelay)
    {
        if (!StageManager.IsDoorOpen(stages, index))
        {
            door.SetLocked(true);
            return;
        }

        bool openedNow = firstTime && !StageManager.IsDoorOpen(stages, index, justCleared);
        if (openedNow) door.PlayUnlock(unlockDelay);
        else door.SetLocked(false);
    }

    /// <summary>
    /// カメラをマップ全体が見えるように設定
    /// </summary>
    private void SetupCamera(StageData stageData)
    {
        if (mainCamera == null)
        {
            mainCamera = Camera.main;
        }

        if (mainCamera == null) return;

        float gridSize = mapSettings.gridSize;
        float mapWidth = stageData.Width * gridSize;
        float mapHeight = stageData.Height * gridSize;

        mainCamera.backgroundColor = VisualTheme.Instance.background;

        // cameraSize が 0 のステージは部屋全体を映す。傾けても入りきる大きさのときだけ
        var gravityCamera = mainCamera.GetComponent<GravityCamera>();
        if (gravityCamera != null)
        {
            float tilted = (mapWidth + mapHeight) / (2f * Mathf.Sqrt(2f)) + cameraPadding;
            if (stageData.cameraSize <= 0 && tilted <= maxRoomCameraSize)
            {
                Vector2 center = new Vector2(
                    (mapWidth / 2f) - (gridSize / 2f) + stageData.cameraOffsetX,
                    (mapHeight / 2f) - (gridSize / 2f) + stageData.cameraOffsetY);
                gravityCamera.FrameRoom(center, new Vector2(mapWidth, mapHeight));
                return;
            }

            if (stageData.cameraSize <= 0)
            {
                Vector2 wideCenter = new Vector2(
                    (mapWidth / 2f) - (gridSize / 2f) + stageData.cameraOffsetX,
                    (mapHeight / 2f) - (gridSize / 2f) + stageData.cameraOffsetY);
                gravityCamera.FollowPlayer(wideCenter, new Vector2(mapWidth, mapHeight), followCameraSize);
                return;
            }

            gravityCamera.FollowPlayer();
        }

        // カメラサイズ（自動計算または手動設定）
        float cameraSize;
        if (stageData.cameraSize > 0)
        {
            cameraSize = stageData.cameraSize;
        }
        else
        {
            // アスペクト比を考慮して自動計算
            float aspectRatio = mainCamera.aspect;
            float sizeByHeight = (mapHeight / 2f) + cameraPadding;
            float sizeByWidth = ((mapWidth / 2f) + cameraPadding) / aspectRatio;
            cameraSize = Mathf.Max(sizeByHeight, sizeByWidth);
        }

        mainCamera.orthographicSize = cameraSize;

        // カメラ位置（マップ中央）
        Vector3 cameraPos = new Vector3(
            (mapWidth / 2f) - (gridSize / 2f) + stageData.cameraOffsetX,
            (mapHeight / 2f) - (gridSize / 2f) + stageData.cameraOffsetY,
            -10f
        );
        mainCamera.transform.position = cameraPos;
    }

    /// <summary>
    /// 現在のステージをアンロード
    /// </summary>
    public void UnloadCurrentStage()
    {
        if (objectsContainer != null)
        {
            Destroy(objectsContainer.gameObject);
            objectsContainer = null;
        }

        isLoaded = false;
        currentStageId = null;
    }

    /// <summary>
    /// 現在のステージをリロード
    /// </summary>
    public void ReloadCurrentStage()
    {
        if (StageManager.CurrentStageData != null)
        {
            LoadStage(StageManager.CurrentStageData);
        }
        else if (!string.IsNullOrEmpty(currentStageId))
        {
            LoadStage(currentStageId);
        }
    }
}
