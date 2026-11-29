using UnityEngine;

/// <summary>
/// 組み込みステージの一覧。Resources/StageCatalog.asset に置く。
/// シーンを開かずにステージを足したり並べ替えたりできるよう、データとして持つ。
/// ワールドごとに、面の並びとマップ部屋を持つ。
/// </summary>
[CreateAssetMenu(menuName = "Mouhitotsu/Stage Catalog", fileName = "StageCatalog")]
public class StageCatalog : ScriptableObject
{
    [System.Serializable]
    public class WorldEntry
    {
        [Tooltip("マップ部屋の名前")]
        public string name = "ワールド";
        [Tooltip("扉から各面に入る部屋のマップ。扉(D)は低い所にあるものから順に面を割り当てる。N は次のワールド、P は前のワールドへの扉")]
        public TextAsset hubMap;
        [Tooltip("遊ぶ順に並べる")]
        public StageData[] stages = new StageData[0];
    }

    [Tooltip("ワールドを順に並べる")]
    public WorldEntry[] worlds = new WorldEntry[0];

    // ワールドに分ける前の持ち方。worlds が空のときだけ読む（古いデータを開いたとき用）
    [HideInInspector] public StageData[] stages = new StageData[0];
    [HideInInspector] public TextAsset hubMap;
    [HideInInspector] public string hubName = "ワールド1";
}
