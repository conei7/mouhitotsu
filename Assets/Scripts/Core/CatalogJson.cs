using System;

/// <summary>
/// 面の一覧を JSON で持つときの形。Assets/Maps/catalog.json がこの形で、ブラウザのエディタが読み書きする。
/// file は Assets/Maps からの場所。map はマップの文字そのもの。ブラウザからゲームへ渡すときは map を入れる
/// </summary>
[Serializable]
public class CatalogJson
{
    public WorldJson[] worlds = new WorldJson[0];
}

[Serializable]
public class WorldJson
{
    public string name = "";
    public string hub = "";
    public string hubMap = "";
    public StageJson[] stages = new StageJson[0];
}

[Serializable]
public class StageJson
{
    public string id = "";
    public string name = "";
    public string file = "";
    public string map = "";
    public string hint = "";
    public bool hintAfterSwitch;
    public bool hintUntilOverview;
    public string theme = "";
    public bool edited;   // ブラウザのエディタで手を入れた面。tools/stage_check のスクリプトは書き換えない
}
