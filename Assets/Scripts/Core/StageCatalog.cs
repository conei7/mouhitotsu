using UnityEngine;

/// <summary>
/// 組み込みステージの一覧。Resources/StageCatalog.asset に置く。
/// シーンを開かずにステージを足したり並べ替えたりできるよう、データとして持つ。
/// </summary>
[CreateAssetMenu(menuName = "Mouhitotsu/Stage Catalog", fileName = "StageCatalog")]
public class StageCatalog : ScriptableObject
{
    [Tooltip("遊ぶ順に並べる")]
    public StageData[] stages = new StageData[0];

    [Header("マップ部屋")]
    [Tooltip("扉から各面に入る部屋のマップ。扉(D)は下の段の左から順に面を割り当てる")]
    public TextAsset hubMap;
    [Tooltip("マップ部屋の名前")]
    public string hubName = "ワールド1";
}
