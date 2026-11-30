using UnityEngine;

/// <summary>
/// ステージデータ構造（JSON保存用）
/// </summary>
[System.Serializable]
public class StageData
{
    /// <summary>
    /// ユニークID（例: "stage_001", "user_abc123"）
    /// </summary>
    public string id;

    /// <summary>
    /// 表示名（例: "Stage 1", "My Custom Map"）
    /// </summary>
    public string name;

    /// <summary>
    /// マップテキストデータ（テキストファイルをアサインする場合は mapTextAsset を使用）
    /// </summary>
    public string mapText;

    /// <summary>
    /// マップテキストファイル（インスペクターからアサイン可能。設定時は mapText より優先される）
    /// </summary>
    public TextAsset mapTextAsset;

    /// <summary>
    /// 画面下に出す1行のヒント（空なら出さない）。20字以内
    /// </summary>
    public string hint;

    /// <summary>
    /// true なら、重力スイッチを踏んだ後のジャンプでヒントを消す。
    /// スイッチを踏んでからの操作を教えるヒントが、踏む前のジャンプで消えないようにする
    /// </summary>
    public bool hintAfterSwitch;

    /// <summary>
    /// true なら、全体を見るキー（Tab か M）を押すまでヒントを残す。広い面で、そのキーを教えるヒントに使う
    /// </summary>
    public bool hintUntilOverview;

    /// <summary>
    /// マップ部屋（扉から各面に入る場所）かどうか。ゴールが無くてもよい
    /// </summary>
    public bool isHub;

    /// <summary>
    /// どのワールドの面か（1から）。ワールドに入っていない面は 0。読み込むときに付ける
    /// </summary>
    [System.NonSerialized] public int world;

    /// <summary>
    /// 組み込みステージかどうか
    /// </summary>
    public bool isBuiltIn;

    /// <summary>
    /// ステージ番号（組み込みステージ用、ソート用）
    /// </summary>
    public int stageNumber;

    /// <summary>
    /// カメラサイズ（0 = 自動計算）
    /// </summary>
    public float cameraSize;

    /// <summary>
    /// カメラオフセット
    /// </summary>
    public float cameraOffsetX;
    public float cameraOffsetY;

    /// <summary>
    /// 作成日時（Unix timestamp）
    /// </summary>
    public long createdAt;

    /// <summary>
    /// カメラオフセットをVector2として取得
    /// </summary>
    public Vector2 CameraOffset => new Vector2(cameraOffsetX, cameraOffsetY);

    /// <summary>
    /// マップの幅（文字数）
    /// </summary>
    public int Width
    {
        get
        {
            string resolvedMapText = GetResolvedMapText();
            if (string.IsNullOrEmpty(resolvedMapText)) return 0;
            string[] lines = resolvedMapText.Split('\n');
            int maxWidth = 0;
            foreach (var line in lines)
            {
                string trimmed = line.TrimEnd('\r');
                if (trimmed.Length > maxWidth) maxWidth = trimmed.Length;
            }
            return maxWidth;
        }
    }

    /// <summary>
    /// マップの高さ（行数）
    /// </summary>
    public int Height
    {
        get
        {
            string resolvedMapText = GetResolvedMapText();
            if (string.IsNullOrEmpty(resolvedMapText)) return 0;
            return resolvedMapText.Split('\n').Length;
        }
    }

    /// <summary>
    /// マップを2D配列として取得
    /// </summary>
    public char[,] GetMapArray()
    {
        string resolvedMapText = GetResolvedMapText();
        if (string.IsNullOrEmpty(resolvedMapText)) return new char[0, 0];

        string[] lines = resolvedMapText.Split('\n');
        int height = lines.Length;
        int width = Width;

        char[,] map = new char[width, height];

        for (int y = 0; y < height; y++)
        {
            string line = lines[height - 1 - y].TrimEnd('\r');  // 上下反転（Unityは下がY=0）
            for (int x = 0; x < width; x++)
            {
                if (x < line.Length)
                {
                    map[x, y] = line[x];
                }
                else
                {
                    map[x, y] = ' ';  // 行が短い場合は空白
                }
            }
        }

        return map;
    }

    /// <summary>
    /// バリデーション
    /// </summary>
    public bool Validate(out string errorMessage)
    {
        errorMessage = "";

        string resolvedMapText = GetResolvedMapText();

        if (string.IsNullOrEmpty(resolvedMapText))
        {
            errorMessage = "マップテキストが空です";
            return false;
        }

        bool hasStart = resolvedMapText.Contains("S");
        bool hasGoal = resolvedMapText.Contains("G");

        if (!hasStart)
        {
            errorMessage = "スタート地点(S)がありません";
            return false;
        }

        if (!hasGoal && !isHub)
        {
            errorMessage = "ゴール(G)がありません";
            return false;
        }

        return true;
    }

    /// <summary>
    /// 新しいステージデータを作成
    /// </summary>
    public static StageData Create(string id, string name, string mapText, bool isBuiltIn = false, int stageNumber = 0)
    {
        return new StageData
        {
            id = id,
            name = name,
            mapText = mapText,
            isBuiltIn = isBuiltIn,
            stageNumber = stageNumber,
            cameraSize = 0,
            cameraOffsetX = 0,
            cameraOffsetY = 0,
            createdAt = System.DateTimeOffset.UtcNow.ToUnixTimeSeconds()
        };
    }

    /// <summary>
    /// 複製を作る。アセットに入っている元データを実行中に書き換えないために使う
    /// </summary>
    public StageData Clone()
    {
        return (StageData)MemberwiseClone();
    }

    public string GetResolvedMapText()
    {
        // TextAsset が直接アサインされていれば優先する
        string source = (mapTextAsset != null) ? mapTextAsset.text : mapText;
        return MapTextCodec.DecodeIfNeeded(source);
    }
}

/// <summary>
/// ステージデータのリスト（JSON保存用）
/// </summary>
[System.Serializable]
public class StageDataList
{
    public StageData[] stages;
}
