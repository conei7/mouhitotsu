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
}
