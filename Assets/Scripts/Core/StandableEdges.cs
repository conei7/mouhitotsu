using UnityEngine;

/// <summary>
/// 箱や切り替え壁のように、動いたり消えたりする1マスの物に付ける。
/// いまの重力で立てる面のふちを、壁と同じ色で光らせる（壁のふちは SurfaceHighlighter が描く）。
/// 隣が壁や別の物でふさがっている面と、開いている切り替え壁は光らせない。
/// </summary>
public class StandableEdges : MonoBehaviour
{
    private static readonly Vector2[] Normals = { Vector2.up, Vector2.down, Vector2.left, Vector2.right };

    private const float Thickness = 0.09f;
    private const float FadeSpeed = 10f;
    private const float NeighborCheckInterval = 0.1f;

    [Tooltip("隣がふさがっているかを調べる相手（壁・箱・切り替え壁）")]
    [SerializeField] private LayerMask solidLayers = 1 << 8;

    private static Mesh quad;
    private static Material sharedMaterial;

    private readonly MeshRenderer[] edges = new MeshRenderer[4];
    private readonly float[] alpha = new float[4];
    private readonly bool[] blocked = new bool[4];
    private MaterialPropertyBlock block;
    private ToggleableWall wall;
    private Collider2D ownCollider;
    private float nextCheck;

    private void Awake()
    {
        wall = GetComponent<ToggleableWall>();
        ownCollider = GetComponent<Collider2D>();
        block = new MaterialPropertyBlock();

        if (quad == null) quad = BuildQuad();
        if (sharedMaterial == null) sharedMaterial = new Material(Shader.Find("Sprites/Default"));

        for (int d = 0; d < 4; d++)
        {
            Vector2 n = Normals[d];
            var child = new GameObject("StandableEdge" + d);
            child.transform.SetParent(transform, false);
            // 面の内側に沿って細い帯を置く。帯の長い向きを面に合わせる
            child.transform.localPosition = n * (0.5f - Thickness * 0.5f);
            child.transform.localRotation = Quaternion.Euler(0f, 0f, Mathf.Abs(n.x) > 0.5f ? 90f : 0f);
            child.transform.localScale = new Vector3(1f, Thickness, 1f);

            child.AddComponent<MeshFilter>().sharedMesh = quad;
            var meshRenderer = child.AddComponent<MeshRenderer>();
            meshRenderer.sharedMaterial = sharedMaterial;
            meshRenderer.sortingOrder = 6;
            meshRenderer.shadowCastingMode = UnityEngine.Rendering.ShadowCastingMode.Off;
            meshRenderer.receiveShadows = false;
            edges[d] = meshRenderer;
            alpha[d] = 0f;
        }

        Apply(1f);
    }

    private void LateUpdate()
    {
        if (Time.time >= nextCheck)
        {
            nextCheck = Time.time + NeighborCheckInterval;
            CheckNeighbors();
        }

        Apply(1f - Mathf.Exp(-FadeSpeed * Time.deltaTime));
    }

    /// <summary>
    /// 面のすぐ外に、壁や別の物があるかを調べる。あればその面には立てないので光らせない
    /// </summary>
    private void CheckNeighbors()
    {
        for (int d = 0; d < 4; d++)
        {
            Vector2 probe = (Vector2)transform.position + Normals[d] * 0.75f;
            Collider2D hit = Physics2D.OverlapPoint(probe, solidLayers);
            // 一方通行の足場は横や裏から抜けられるので、ふさいでいると数えない
            blocked[d] = hit != null && hit != ownCollider && !hit.isTrigger && !hit.TryGetComponent(out OneWayBlock _);
        }
    }

    private void Apply(float t)
    {
        Vector2 gravity = GravityController.Instance != null
            ? GravityController.Instance.CombinedGravity
            : Physics2D.gravity;
        if (gravity.sqrMagnitude < 0.01f) gravity = Vector2.zero;

        bool solid = wall == null || wall.IsSolid;
        Color color = VisualTheme.Instance.standableEdge;

        for (int d = 0; d < 4; d++)
        {
            if (edges[d] == null) continue;

            bool lit = solid && !blocked[d] && SurfaceMotor.Standable(Normals[d], gravity);
            alpha[d] = Mathf.Lerp(alpha[d], lit ? 1f : 0f, t);

            bool visible = alpha[d] > 0.01f;
            if (edges[d].enabled != visible) edges[d].enabled = visible;
            if (!visible) continue;

            block.SetColor("_Color", new Color(color.r, color.g, color.b, color.a * alpha[d]));
            edges[d].SetPropertyBlock(block);
        }
    }

    private static Mesh BuildQuad()
    {
        var mesh = new Mesh { name = "StandableEdgeQuad" };
        mesh.SetVertices(new[]
        {
            new Vector3(-0.5f, -0.5f, 0f), new Vector3(0.5f, -0.5f, 0f),
            new Vector3(0.5f, 0.5f, 0f), new Vector3(-0.5f, 0.5f, 0f),
        });
        mesh.SetTriangles(new[] { 0, 2, 1, 0, 3, 2 }, 0);
        mesh.RecalculateBounds();
        return mesh;
    }
}
