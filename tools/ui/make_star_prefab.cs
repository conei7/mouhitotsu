// 取らなくてもよい星（マップの記号 *）のプレハブを作る。Assets/Resources/StarPickup.prefab に書く。
// 実行: umcp -i mouhitotsu code execute -f tools/ui/make_star_prefab.cs
// 見た目は文字の★（フォントに字がある）。取る範囲は半径0.38マスの円
var font = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_FontAsset>("Assets/Fonts/NotoSansJP-SemiBold SDF.asset");
if (font == null) return "no font";

var root = new GameObject("StarPickup");
var hit = root.AddComponent<CircleCollider2D>();
hit.isTrigger = true;
hit.radius = 0.38f;
root.AddComponent<StarPickup>();

var glyph = new GameObject("Glyph");
glyph.transform.SetParent(root.transform, false);
var text = glyph.AddComponent<TMPro.TextMeshPro>();
text.font = font;
text.text = "★";
text.fontSize = 7f;
text.alignment = TMPro.TextAlignmentOptions.Center;
text.enableWordWrapping = false;
text.color = new Color(1f, 0.82f, 0.4f);
text.rectTransform.sizeDelta = new Vector2(1.4f, 1.4f);
text.sortingOrder = 3;

// ゴールと同じく、ゆっくりふくらんで回る
var pulse = glyph.AddComponent<Pulse>();
var so = new UnityEditor.SerializedObject(pulse);
so.FindProperty("scaleAmount").floatValue = 0.1f;
so.FindProperty("scaleSpeed").floatValue = 4f;
so.FindProperty("rotateSpeed").floatValue = 30f;
so.ApplyModifiedPropertiesWithoutUndo();

string path = "Assets/Resources/StarPickup.prefab";
UnityEditor.PrefabUtility.SaveAsPrefabAsset(root, path);
UnityEngine.Object.DestroyImmediate(root);
return "saved " + path;
