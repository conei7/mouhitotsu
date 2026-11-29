using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 今の重力で立てる面のふちを光らせる。
/// 壁の外に面した辺を上下左右の向きごとにまとめ、向きごとに明るさを切り替える。
/// </summary>
public class SurfaceHighlighter : MonoBehaviour
{
    private static readonly Vector2[] Normals = { Vector2.up, Vector2.down, Vector2.left, Vector2.right };
    private static readonly Vector2Int[] Neighbors =
    {
        new Vector2Int(0, 1), new Vector2Int(0, -1), new Vector2Int(-1, 0), new Vector2Int(1, 0)
    };

    private const float Thickness = 0.09f;
    private const float FadeSpeed = 10f;

    private readonly Material[] materials = new Material[4];
    private readonly float[] alpha = new float[4];
    private readonly List<Mesh> meshes = new List<Mesh>();

    /// <summary>
    /// 壁のマス一覧からふちのメッシュを作る。origin はマス (0,0) の中心の位置
    /// </summary>
    public static SurfaceHighlighter Create(Transform parent, HashSet<Vector2Int> solid, float gridSize, Vector2 origin)
    {
        var go = new GameObject("SurfaceHighlights");
        go.transform.SetParent(parent, false);
        var highlighter = go.AddComponent<SurfaceHighlighter>();
        highlighter.Build(solid, gridSize, origin);
        return highlighter;
    }

    private void Build(HashSet<Vector2Int> solid, float gridSize, Vector2 origin)
    {
        Shader shader = Shader.Find("Sprites/Default");
        float halfCell = gridSize * 0.5f;

        // 壁全体の範囲。その外へ向いた辺はプレイヤーが触れないので光らせない
        int minX = int.MaxValue, minY = int.MaxValue, maxX = int.MinValue, maxY = int.MinValue;
        foreach (Vector2Int cell in solid)
        {
            minX = Mathf.Min(minX, cell.x); maxX = Mathf.Max(maxX, cell.x);
            minY = Mathf.Min(minY, cell.y); maxY = Mathf.Max(maxY, cell.y);
        }

        for (int d = 0; d < 4; d++)
        {
            var vertices = new List<Vector3>();
            var triangles = new List<int>();
            Vector2 n = Normals[d];
            Vector2 t = new Vector2(n.y, -n.x);

            foreach (Vector2Int cell in solid)
            {
                Vector2Int next = cell + Neighbors[d];
                if (solid.Contains(next)) continue;
                if (next.x < minX || next.x > maxX || next.y < minY || next.y > maxY) continue;

                Vector2 center = origin + new Vector2(cell.x, cell.y) * gridSize;
                Vector2 outer = center + n * halfCell;
                Vector2 inner = outer - n * Thickness;

                int i = vertices.Count;
                vertices.Add(outer - t * halfCell);
                vertices.Add(outer + t * halfCell);
                vertices.Add(inner + t * halfCell);
                vertices.Add(inner - t * halfCell);
                triangles.Add(i); triangles.Add(i + 1); triangles.Add(i + 2);
                triangles.Add(i); triangles.Add(i + 2); triangles.Add(i + 3);
            }

            var mesh = new Mesh { name = "SurfaceEdges" + d };
            if (vertices.Count > 60000) mesh.indexFormat = UnityEngine.Rendering.IndexFormat.UInt32;
            mesh.SetVertices(vertices);
            mesh.SetTriangles(triangles, 0);
            mesh.RecalculateBounds();
            meshes.Add(mesh);

            var child = new GameObject("Edges" + d);
            child.transform.SetParent(transform, false);
            child.AddComponent<MeshFilter>().sharedMesh = mesh;
            var meshRenderer = child.AddComponent<MeshRenderer>();
            materials[d] = new Material(shader);
            meshRenderer.sharedMaterial = materials[d];
            meshRenderer.sortingOrder = 5;
            meshRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            meshRenderer.receiveShadows = false;

            alpha[d] = 0f;
        }

        Apply(1f);
    }

    private void Update()
    {
        Apply(1f - Mathf.Exp(-FadeSpeed * Time.deltaTime));
    }

    private void Apply(float t)
    {
        Vector2 gravity = GravityController.Instance != null
            ? GravityController.Instance.CombinedGravity
            : Physics2D.gravity;
        if (gravity.sqrMagnitude < 0.01f) gravity = Vector2.zero;

        Color color = VisualTheme.Instance.standableEdge;
        for (int d = 0; d < 4; d++)
        {
            if (materials[d] == null) continue;
            float target = SurfaceMotor.Standable(Normals[d], gravity) ? 1f : 0f;
            alpha[d] = Mathf.Lerp(alpha[d], target, t);
            materials[d].color = new Color(color.r, color.g, color.b, color.a * alpha[d]);
        }
    }

    private void OnDestroy()
    {
        foreach (var material in materials)
        {
            if (material != null) Destroy(material);
        }
        foreach (var mesh in meshes)
        {
            if (mesh != null) Destroy(mesh);
        }
    }
}
