using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 壁に厚みを見せる（2026-12-22）。
///   部屋の床の、壁に接する所へ薄い影を落とす。
///   壁は部屋から奥へ行くほど暗くする。平たい色の板ではなく、かたまりに見える。
/// 頂点の色で塗るメッシュを1つずつ作る。仕掛けの当たりには関わらない
/// </summary>
public class WallShade : MonoBehaviour
{
    private static readonly Vector2Int[] Sides =
    {
        new Vector2Int(0, 1), new Vector2Int(0, -1), new Vector2Int(-1, 0), new Vector2Int(1, 0)
    };

    private const float ShadowWidth = 0.5f;     // 床に落とす影の幅（マス）
    private const float ShadowAlpha = 0.32f;
    private const float DepthStep = 0.07f;      // 壁が部屋から1マス奥へ行くごとに暗くする量
    private const float DepthMax = 0.38f;
    private const int ShadowOrder = -9;         // 部屋の地（-10）の上、漂う粒（-5）の下
    private const int DepthOrder = 1;           // 壁（0）の上、立てる面のふち（5）の下

    private readonly List<Mesh> meshes = new List<Mesh>();
    private Material material;

    /// <summary>壁のマスから影と奥の暗さを作る。マス (0,0) の中心が原点</summary>
    public static WallShade Create(Transform parent, HashSet<Vector2Int> solid, int width, int height, float gridSize)
    {
        var go = new GameObject("WallShade");
        go.transform.SetParent(parent, false);
        var shade = go.AddComponent<WallShade>();
        shade.Build(solid, width, height, gridSize);
        return shade;
    }

    private void Build(HashSet<Vector2Int> solid, int width, int height, float g)
    {
        material = new Material(Shader.Find("Sprites/Default"));
        float half = g * 0.5f;
        bool Inside(Vector2Int c) => c.x >= 0 && c.y >= 0 && c.x < width && c.y < height;

        // 床の影。壁のマスの、部屋に面した辺ごとに、床の側へ濃い→薄いの帯を置く
        var sv = new List<Vector3>();
        var sc = new List<Color>();
        var st = new List<int>();
        var dark = new Color(0f, 0f, 0f, ShadowAlpha);
        var clear = new Color(0f, 0f, 0f, 0f);
        foreach (Vector2Int cell in solid)
        {
            foreach (Vector2Int side in Sides)
            {
                Vector2Int next = cell + side;
                if (solid.Contains(next) || !Inside(next)) continue;
                Vector2 n = side;
                Vector2 t = new Vector2(n.y, -n.x);
                Vector2 face = (Vector2)cell * g + n * half;
                Vector2 outer = face + n * ShadowWidth * g;
                int i = sv.Count;
                sv.Add(face - t * half); sv.Add(face + t * half); sv.Add(outer + t * half); sv.Add(outer - t * half);
                sc.Add(dark); sc.Add(dark); sc.Add(clear); sc.Add(clear);
                st.Add(i); st.Add(i + 1); st.Add(i + 2); st.Add(i); st.Add(i + 2); st.Add(i + 3);
            }
        }
        AddMesh("Shadow", sv, sc, st, ShadowOrder);

        // 壁の奥の暗さ。部屋（壁でないマス）からの近さを数え、マスの角ごとに平均して滑らかにする
        var depth = new Dictionary<Vector2Int, int>();
        var queue = new Queue<Vector2Int>();
        for (int x = 0; x < width; x++)
        for (int y = 0; y < height; y++)
        {
            var c = new Vector2Int(x, y);
            if (solid.Contains(c)) continue;
            depth[c] = 0;
            queue.Enqueue(c);
        }
        while (queue.Count > 0)
        {
            Vector2Int c = queue.Dequeue();
            foreach (Vector2Int side in Sides)
            {
                Vector2Int next = c + side;
                if (!solid.Contains(next) || depth.ContainsKey(next)) continue;
                depth[next] = depth[c] + 1;
                queue.Enqueue(next);
            }
        }
        int far = 0;
        foreach (int d in depth.Values) far = Mathf.Max(far, d);

        float Corner(Vector2Int cell, int dx, int dy)
        {
            // 角に接する4マスの深さの平均。部屋のマスは0、壁の外（面の外）は奥と同じに数える
            float sum = 0f;
            for (int ox = 0; ox <= 1; ox++)
            for (int oy = 0; oy <= 1; oy++)
            {
                var c = new Vector2Int(cell.x + (dx > 0 ? ox : -ox), cell.y + (dy > 0 ? oy : -oy));
                sum += depth.TryGetValue(c, out int d) ? d : (solid.Contains(c) ? far : far + 1);
            }
            return Mathf.Min(DepthMax, Mathf.Max(0f, sum / 4f - 0.5f) * DepthStep);
        }

        var dv = new List<Vector3>();
        var dc = new List<Color>();
        var dt = new List<int>();
        foreach (Vector2Int cell in solid)
        {
            Vector2 p = (Vector2)cell * g;
            int i = dv.Count;
            dv.Add(p + new Vector2(-half, -half)); dc.Add(new Color(0f, 0f, 0f, Corner(cell, -1, -1)));
            dv.Add(p + new Vector2(-half, half)); dc.Add(new Color(0f, 0f, 0f, Corner(cell, -1, 1)));
            dv.Add(p + new Vector2(half, half)); dc.Add(new Color(0f, 0f, 0f, Corner(cell, 1, 1)));
            dv.Add(p + new Vector2(half, -half)); dc.Add(new Color(0f, 0f, 0f, Corner(cell, 1, -1)));
            dt.Add(i); dt.Add(i + 1); dt.Add(i + 2); dt.Add(i); dt.Add(i + 2); dt.Add(i + 3);
        }
        AddMesh("Depth", dv, dc, dt, DepthOrder);
    }

    private void AddMesh(string name, List<Vector3> v, List<Color> c, List<int> t, int order)
    {
        var mesh = new Mesh { name = name };
        if (v.Count > 60000) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
        mesh.SetVertices(v);
        mesh.SetColors(c);
        mesh.SetTriangles(t, 0);
        mesh.RecalculateBounds();
        meshes.Add(mesh);

        var child = new GameObject(name);
        child.transform.SetParent(transform, false);
        child.AddComponent<MeshFilter>().sharedMesh = mesh;
        var r = child.AddComponent<MeshRenderer>();
        r.sharedMaterial = material;
        r.sortingOrder = order;
        r.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
        r.receiveShadows = false;
    }

    private void OnDestroy()
    {
        if (material != null) Destroy(material);
        foreach (Mesh mesh in meshes)
        {
            if (mesh != null) Destroy(mesh);
        }
    }
}
