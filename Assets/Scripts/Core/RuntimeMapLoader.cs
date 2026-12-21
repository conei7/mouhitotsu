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

    [Header("World gate")]
    [Tooltip("関所が開く演出で、マップ部屋に入ってからカメラが寄り始めるまでの秒数（扉の印と開く演出の後）")]
    public float gateStartDelay = 1.5f;
    [Tooltip("カメラが関所へ寄りきるまで待つ秒数")]
    public float gateFocusTime = 0.8f;
    [Tooltip("関所が消えてから、カメラが部屋へ戻るまでの秒数")]
    public float gateHoldTime = 1.0f;
    [Tooltip("関所へ寄ったときのカメラの大きさの下限")]
    public float gateFocusSize = 4.5f;

    // 今のマップ部屋の関所（=）。無ければ null
    private WorldGate currentGate;
    private Coroutine gateRoutine;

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

        // マップ生成。色はワールドごとに変える
        VisualTheme.UseWorld(stageData.world > 0 ? stageData.world : stageData.isHub ? StageManager.CurrentWorld : 0);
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
        // 壁を1枚足すたびに形を作り直すと、壁の数の2乗の時間がかかる（壁5000枚で約20秒）。全部置いてから1回だけ作る
        composite.generationType = CompositeCollider2D.GenerationType.Manual;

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
                if (symbol == '=')
                {
                    PlaceGateCell(x, y, gridSize);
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
                    if (symbol == '#')
                    {
                        var wallRenderer = obj.GetComponent<SpriteRenderer>();
                        if (wallRenderer != null) wallRenderer.color = VisualTheme.Instance.CurrentWall;
                    }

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

        composite.GenerateGeometry();
        currentSolidCells = solidCells;
        if (currentGate != null) currentGate.Initialize();
        SurfaceHighlighter.Create(objectsContainer, solidCells, gridSize, Vector2.zero);
        WallShade.Create(objectsContainer, solidCells, width, height, gridSize);

        // 背景のマス目。距離をマスで数えられるようにする
        GameObject backdropPrefab = Resources.Load<GameObject>("RoomBackdrop");
        if (backdropPrefab != null)
        {
            GameObject backdrop = Instantiate(backdropPrefab, objectsContainer);
            backdrop.transform.position = new Vector3((width - 1) * gridSize * 0.5f, (height - 1) * gridSize * 0.5f, 0f);
            var backdropRenderer = backdrop.GetComponent<SpriteRenderer>();
            if (backdropRenderer != null)
            {
                backdropRenderer.size = new Vector2(width * gridSize, height * gridSize);
                backdropRenderer.color = VisualTheme.Instance.CurrentFloor;
            }
        }

        // 奥で漂う粒・画面の端の暗がり・一瞬の光（2026-12-22）
        var atmospherePrefab = Resources.Load<Atmosphere>("Atmosphere");
        if (atmospherePrefab != null)
        {
            Atmosphere atmosphere = Instantiate(atmospherePrefab, objectsContainer);
            atmosphere.transform.position = Vector3.zero;
            var room = new Rect(-0.5f * gridSize, -0.5f * gridSize, width * gridSize, height * gridSize);
            atmosphere.Init(room, Color.Lerp(VisualTheme.Instance.CurrentWall, Color.white, 0.55f));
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
    /// 関所（=）のマスを置く。1つのマップ部屋の = は1つの関所にまとめ、当たり判定もつなげる
    /// </summary>
    private void PlaceGateCell(int x, int y, float gridSize)
    {
        if (mapSettings.wallPrefab == null) return;
        if (currentGate == null)
        {
            GameObject gateObject = new GameObject("WorldGate");
            gateObject.transform.SetParent(objectsContainer);
            gateObject.layer = LayerMask.NameToLayer("Ground");
            var rb = gateObject.AddComponent<Rigidbody2D>();
            rb.bodyType = RigidbodyType2D.Static;
            var comp = gateObject.AddComponent<CompositeCollider2D>();
            comp.geometryType = CompositeCollider2D.GeometryType.Polygons;
            currentGate = gateObject.AddComponent<WorldGate>();
        }
        GameObject cell = Instantiate(mapSettings.wallPrefab, new Vector3(x * gridSize, y * gridSize, 0), Quaternion.identity, currentGate.transform);
        cell.name = $"Gate_{x}_{y}";
        var box = cell.GetComponent<BoxCollider2D>();
        if (box != null) box.usedByComposite = true;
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

        // 面を半分クリアすると、次のワールドへの扉と関所（=）が開く。いまのクリアで半分に届いたなら演出を見せる
        // 数えるのは扉のある面だけ。扉の無い候補の面で、関所が遠くならないようにする
        List<StageData> doorStages = database != null ? database.GetDoorStages(world) : stages;
        bool halfCleared = StageManager.IsWorldHalfCleared(doorStages);
        bool gateOpensNow = halfCleared && firstTime && !StageManager.IsWorldHalfCleared(doorStages, justCleared);
        StageDoor nextDoor = null;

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

            // 次のワールドへの扉は、面を半分クリアすると開く。前のワールドへの扉はいつでも開いている
            if (door.LinkDelta > 0)
            {
                nextDoor = door;
                door.SetLocked(!halfCleared || gateOpensNow);
            }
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

        if (gateOpensNow && (currentGate != null || nextDoor != null))
        {
            gateRoutine = StartCoroutine(OpenGateRoutine(currentGate, nextDoor));
        }
        else if (halfCleared && currentGate != null)
        {
            currentGate.RemoveNow();
            currentGate = null;
        }
    }

    /// <summary>
    /// 半分クリアした瞬間の演出。カメラを関所へ寄せて消して見せ、次のワールドへの扉も開ける。
    /// 見せている間はプレイヤーを動かさない
    /// </summary>
    private System.Collections.IEnumerator OpenGateRoutine(WorldGate gate, StageDoor nextDoor)
    {
        GameInput.Blocked = true;
        yield return new WaitForSeconds(gateStartDelay);
        GravityCamera cam = mainCamera != null ? mainCamera.GetComponent<GravityCamera>() : null;

        // 関所は消えると null になるので、場所は先に取っておく
        bool hasGate = gate != null;
        Vector2 gateCenter = hasGate ? gate.Center : Vector2.zero;
        if (hasGate)
        {
            Vector2 extent = gate.Extent;
            float size = Mathf.Max(gateFocusSize, Mathf.Max(extent.x, extent.y) * 0.5f + 2f);
            if (cam != null) cam.Focus(gateCenter, size);
            yield return new WaitForSeconds(gateFocusTime);
            gate.Open();
            if (currentGate == gate) currentGate = null;
            yield return new WaitForSeconds(0.5f);
        }

        if (nextDoor != null && nextDoor.gameObject.activeInHierarchy)
        {
            // 扉が関所から離れているときは、扉へも寄って開くところを見せる
            bool far = !hasGate || Vector2.Distance(gateCenter, nextDoor.transform.position) > 5f;
            if (far && cam != null)
            {
                cam.Focus(nextDoor.transform.position, gateFocusSize);
                yield return new WaitForSeconds(gateFocusTime);
            }
            nextDoor.PlayUnlock(0f);
        }

        yield return new WaitForSeconds(gateHoldTime);
        if (cam != null) cam.Release();
        yield return new WaitForSeconds(0.4f);
        GameInput.Blocked = false;
        gateRoutine = null;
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

        mainCamera.backgroundColor = VisualTheme.Instance.CurrentBackground;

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
        StopGateRoutine();
        currentGate = null;
        if (objectsContainer != null)
        {
            Destroy(objectsContainer.gameObject);
            objectsContainer = null;
        }

        isLoaded = false;
        currentStageId = null;
    }

    private void StopGateRoutine()
    {
        if (gateRoutine != null) StopCoroutine(gateRoutine);
        gateRoutine = null;
        GameInput.Blocked = false;
        GravityCamera cam = mainCamera != null ? mainCamera.GetComponent<GravityCamera>() : null;
        if (cam != null) cam.Release();
    }

    private void OnDestroy()
    {
        if (Instance == this) GameInput.Blocked = false;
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
