using System.Collections;
using System.Collections.Generic;
using UnityEngine;
using UnityEngine.SceneManagement;

/// <summary>
/// 小さな四角を飛び散らせる演出と、ものを一瞬ふくらませる演出。
/// 粒はプレハブ（Resources/EffectPiece）から作って使い回す。
/// </summary>
public class Effects : MonoBehaviour
{
    private class Piece
    {
        public Transform transform;
        public SpriteRenderer renderer;
        public Vector2 velocity;
        public float life;
        public float maxLife;
        public float size;
        public Color color;
        public bool active;
    }

    private const string PiecePrefabPath = "EffectPiece";
    private const float Drag = 4f;

    private static Effects instance;

    private readonly List<Piece> pieces = new List<Piece>();
    private readonly Dictionary<Transform, Vector3> popBaseScales = new Dictionary<Transform, Vector3>();
    private GameObject piecePrefab;

    private static Effects Instance
    {
        get
        {
            if (instance == null)
            {
                var go = new GameObject("Effects");
                instance = go.AddComponent<Effects>();
                DontDestroyOnLoad(go);
            }
            return instance;
        }
    }

    private void Awake()
    {
        piecePrefab = Resources.Load<GameObject>(PiecePrefabPath);
        SceneManager.sceneLoaded += OnSceneLoaded;
    }

    private void OnDestroy()
    {
        SceneManager.sceneLoaded -= OnSceneLoaded;
        if (instance == this) instance = null;
    }

    private void OnSceneLoaded(Scene scene, LoadSceneMode mode)
    {
        foreach (Piece piece in pieces) Deactivate(piece);
        popBaseScales.Clear();
    }

    /// <summary>
    /// 粒を飛び散らせる。direction がゼロなら全方向、そうでなければその向きを中心に spreadDegrees の幅で飛ばす
    /// </summary>
    public static void Burst(Vector2 position, Color color, int count, float speed, float life, float size,
        Vector2 direction = default, float spreadDegrees = 360f)
    {
        Instance.Spawn(position, color, count, speed, life, size, direction, spreadDegrees);
    }

    /// <summary>
    /// 粒を輪の形にそろえて広げる。向きも速さもそろえるので、散らばらずに輪に見える
    /// </summary>
    public static void Ring(Vector2 position, Color color, int count, float speed, float life, float size)
    {
        Instance.SpawnRing(position, color, count, speed, life, size);
    }

    /// <summary>
    /// 一瞬ふくらませて元に戻す。押した・切り替わったという手応えに使う
    /// </summary>
    public static void Pop(Transform target, float amount = 0.3f, float time = 0.18f)
    {
        if (target == null) return;
        Instance.StartCoroutine(Instance.PopRoutine(target, amount, time));
    }

    private void Spawn(Vector2 position, Color color, int count, float speed, float life, float size,
        Vector2 direction, float spreadDegrees)
    {
        if (piecePrefab == null) return;

        float baseAngle = direction.sqrMagnitude > 0.0001f
            ? Mathf.Atan2(direction.y, direction.x) * Mathf.Rad2Deg
            : 0f;
        if (direction.sqrMagnitude <= 0.0001f) spreadDegrees = 360f;

        for (int i = 0; i < count; i++)
        {
            Piece piece = GetPiece();
            float angle = (baseAngle + Random.Range(-spreadDegrees * 0.5f, spreadDegrees * 0.5f)) * Mathf.Deg2Rad;
            float pieceSpeed = speed * Random.Range(0.5f, 1f);

            piece.velocity = new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * pieceSpeed;
            piece.maxLife = life * Random.Range(0.7f, 1f);
            piece.life = piece.maxLife;
            piece.size = size * Random.Range(0.6f, 1f);
            piece.color = color;
            piece.active = true;

            piece.transform.position = position;
            piece.transform.rotation = Quaternion.Euler(0f, 0f, Random.Range(0f, 90f));
            piece.transform.localScale = Vector3.one * piece.size;
            piece.renderer.color = color;
            piece.transform.gameObject.SetActive(true);
        }
    }

    private void SpawnRing(Vector2 position, Color color, int count, float speed, float life, float size)
    {
        if (piecePrefab == null || count <= 0) return;

        for (int i = 0; i < count; i++)
        {
            Piece piece = GetPiece();
            float angle = Mathf.PI * 2f * i / count;

            piece.velocity = new Vector2(Mathf.Cos(angle), Mathf.Sin(angle)) * speed;
            piece.maxLife = life;
            piece.life = life;
            piece.size = size;
            piece.color = color;
            piece.active = true;

            piece.transform.position = position;
            piece.transform.rotation = Quaternion.Euler(0f, 0f, angle * Mathf.Rad2Deg);
            piece.transform.localScale = Vector3.one * size;
            piece.renderer.color = color;
            piece.transform.gameObject.SetActive(true);
        }
    }

    private Piece GetPiece()
    {
        foreach (Piece existing in pieces)
        {
            if (!existing.active) return existing;
        }

        GameObject go = Instantiate(piecePrefab, transform);
        var piece = new Piece
        {
            transform = go.transform,
            renderer = go.GetComponent<SpriteRenderer>(),
        };
        pieces.Add(piece);
        return piece;
    }

    private void Update()
    {
        float dt = Time.deltaTime;
        float damping = Mathf.Exp(-Drag * dt);

        foreach (Piece piece in pieces)
        {
            if (!piece.active) continue;

            piece.life -= dt;
            if (piece.life <= 0f)
            {
                Deactivate(piece);
                continue;
            }

            piece.velocity *= damping;
            piece.transform.position += (Vector3)(piece.velocity * dt);

            float k = piece.life / piece.maxLife;
            piece.transform.localScale = Vector3.one * (piece.size * k);
            Color c = piece.color;
            c.a *= k;
            piece.renderer.color = c;
        }
    }

    private static void Deactivate(Piece piece)
    {
        piece.active = false;
        if (piece.transform != null) piece.transform.gameObject.SetActive(false);
    }

    private IEnumerator PopRoutine(Transform target, float amount, float time)
    {
        if (!popBaseScales.TryGetValue(target, out Vector3 baseScale))
        {
            baseScale = target.localScale;
            popBaseScales[target] = baseScale;
        }

        float t = 0f;
        while (t < time)
        {
            if (target == null) yield break;
            t += Time.deltaTime;
            float k = 1f - Mathf.Clamp01(t / time);
            target.localScale = baseScale * (1f + amount * k * k);
            yield return null;
        }

        if (target != null) target.localScale = baseScale;
    }
}
