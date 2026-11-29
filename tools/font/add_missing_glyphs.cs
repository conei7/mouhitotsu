// Temp/font_chars.txt の文字のうち、太字のフォントに無いものを足す。Editor の中で実行する（collect_chars.py を参照）
string chars = System.IO.File.ReadAllText("Temp/font_chars.txt");
TMPro.TMP_FontAsset font = UnityEditor.AssetDatabase.LoadAssetAtPath<TMPro.TMP_FontAsset>("Assets/Fonts/NotoSansJP-SemiBold SDF.asset");
if (font == null) return "no font asset";
UnityEngine.Font source = UnityEditor.AssetDatabase.LoadAssetAtPath<UnityEngine.Font>("Assets/Fonts/NotoSansJP-SemiBold.ttf");
if (source == null) return "no source ttf";

// いま足りない文字を数える
uint[] missingCodes;
font.HasCharacters(chars, out missingCodes, false, false);
int before = missingCodes != null ? missingCodes.Length : 0;
if (before == 0) return "nothing missing (" + chars.Length + " checked)";
System.Text.StringBuilder sb = new System.Text.StringBuilder();
foreach (uint code in missingCodes)
{
    if (code >= 0xD800 || code < 0x20) continue;   // 絵文字の片割れや制御文字は足さない
    sb.Append((char)code);
}
string missingBefore = sb.ToString();

// 一時的に動的にして文字を足し、静的に戻す
UnityEditor.SerializedObject so = new UnityEditor.SerializedObject(font);
so.FindProperty("m_SourceFontFile").objectReferenceValue = source;
so.FindProperty("m_AtlasPopulationMode").intValue = 1;
so.ApplyModifiedPropertiesWithoutUndo();
font.ReadFontAssetDefinition();

string missing;
bool all = font.TryAddCharacters(missingBefore, out missing, false);

so.Update();
so.FindProperty("m_AtlasPopulationMode").intValue = 0;
so.FindProperty("m_SourceFontFile").objectReferenceValue = null;
so.ApplyModifiedPropertiesWithoutUndo();
UnityEditor.EditorUtility.SetDirty(font);
if (font.atlasTextures != null) foreach (UnityEngine.Texture2D tex in font.atlasTextures) if (tex != null) UnityEditor.EditorUtility.SetDirty(tex);
UnityEditor.AssetDatabase.SaveAssets();
return "missing before=" + before + " (" + missingBefore + ") added all=" + all + " still missing='" + missing + "'";
