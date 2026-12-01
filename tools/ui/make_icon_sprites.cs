// Assets/Sprites/UiIcons.png（tools/ui/make_icons.py が作る）を切り分け、TextMeshPro の文字の中に出せるようにする。
// 使い方: C:/Dev/Unity/tools/umcp -i mouhitotsu code execute -f tools/ui/make_icon_sprites.cs
// 文字の中では <sprite="UiIcons" name="restart" tint=1> のように書く（UiText.cs の Icon を使う）。
string[] names = { "restart", "home", "gear", "pause", "door", "overview" };
const int cell = 128;
const string texPath = "Assets/Sprites/UiIcons.png";
const string assetPath = "Assets/TextMesh Pro/Resources/Sprite Assets/UiIcons.asset";

UnityEditor.AssetDatabase.ImportAsset(texPath, UnityEditor.ImportAssetOptions.ForceUpdate);
var ti = (UnityEditor.TextureImporter)UnityEditor.AssetImporter.GetAtPath(texPath);
if (ti == null) return "no texture at " + texPath;
ti.textureType = UnityEditor.TextureImporterType.Sprite;
ti.spriteImportMode = UnityEditor.SpriteImportMode.Multiple;
ti.alphaIsTransparency = true;
ti.mipmapEnabled = false;
ti.filterMode = UnityEngine.FilterMode.Bilinear;
ti.textureCompression = UnityEditor.TextureImporterCompression.Uncompressed;
var metas = new UnityEditor.SpriteMetaData[names.Length];
for (int i = 0; i < names.Length; i++)
{
    metas[i] = new UnityEditor.SpriteMetaData
    {
        name = names[i],
        rect = new UnityEngine.Rect(i * cell, 0, cell, cell),
        alignment = (int)UnityEngine.SpriteAlignment.Center,
        pivot = new UnityEngine.Vector2(0.5f, 0.5f),
    };
}
#pragma warning disable 618
ti.spritesheet = metas;
#pragma warning restore 618
ti.SaveAndReimport();

// 2回め以降は絵を取り込み直すだけでよい。絵の名前が同じなら、文字の側の設定はそのまま使える
// 絵の数を変えたときは、UiIcons.asset を Editor で消してから実行し直す
// 絵の置き方。作ったままだと絵の中心が文字の線（ベースライン）の上に来て、左へ半分はみ出す。
// 左の端を文字の位置に合わせ、絵の中心を大文字の高さの半分に合わせる。少し大きくする
System.Func<TMPro.TMP_SpriteAsset, string> place = sa =>
{
    const float scale = 1.25f;
    // 絵の高さ 128 が、フォントの ascent（Noto Sans JP で 83.52 / 72）に合わせて描かれる。
    // 大文字の高さの半分（27 / 72）は、絵の単位で 27 * 128 / 83.52 ≒ 41
    const float middle = 41f;
    foreach (var g in sa.spriteGlyphTable)
    {
        g.metrics = new UnityEngine.TextCore.GlyphMetrics(cell, cell, 6f, cell * 0.5f + middle / scale, cell + 12f);
        g.scale = scale;
    }
    sa.UpdateLookupTables();
    UnityEditor.EditorUtility.SetDirty(sa);
    UnityEditor.AssetDatabase.SaveAssets();
    return "placed " + sa.spriteGlyphTable.Count + " sprites";
};

var existing = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_SpriteAsset>(assetPath);
if (existing != null) return "reimported texture; sprite asset kept, " + place(existing);
var tex = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Texture2D>(texPath);
UnityEditor.Selection.activeObject = tex;
bool ran = UnityEditor.EditorApplication.ExecuteMenuItem("Assets/Create/TextMeshPro/Sprite Asset");
const string made = "Assets/Sprites/UiIcons.asset";
if (UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Object>(made) == null) return "sprite asset was not created (menu ran=" + ran + ")";
string moved = UnityEditor.AssetDatabase.MoveAsset(made, assetPath);
if (!string.IsNullOrEmpty(moved)) return "move failed: " + moved;

var sprites = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_SpriteAsset>(assetPath);
var found = new System.Collections.Generic.List<string>();
foreach (var c in sprites.spriteCharacterTable) found.Add(c.name);
return "ok: " + string.Join(",", found) + "; " + place(sprites);
