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
        public bool converge;   // 外から中へ寄ってくる粒。遅くならず、出てくるときも薄い
    }

    /// <summary>膨らむ前の大きさ。続けて膨らませても、ここへ戻す</summary>
    private struct PopBase
    {
        public Vector3 scale;
        public BoxCollider2D hit;
        public Vector2 size, offset;
    }

    private const string PiecePrefabPath = "EffectPiece";
    private const float Drag = 4f;
    private const float HitStopScale = 0.02f;

    private static Effects instance;

    private readonly List<Piece> pieces = new List<Piece>();
    private readonly Dictionary<Transform, PopBase> popBases = new Dictionary<Transform, PopBase>();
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
        popBases.Clear();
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

    /// <summary>
    /// 輪の外から中心へ粒を寄せる。ゴールが吸い込んでいるように見せる
    /// </summary>
    public static void Converge(Vector2 center, Color color, int count, float radius, float life, float size)
    {
        Instance.SpawnConverge(center, color, count, radius, life, size);
    }

    /// <summary>
    /// 一瞬だけ時間をほぼ止める。やられた・クリアした瞬間の手応えに使う。
    /// ポーズ（timeScale 0）や、ほかの止め中には何もしない
    /// </summary>
    public static void HitStop(float seconds)
    {
        if (seconds <= 0f || Time.timeScale != 1f) return;
        Instance.StartCoroutine(Instance.HitStopRoutine(seconds));
    }

    private IEnumerator HitStopRoutine(float seconds)
    {
        Time.timeScale = HitStopScale;
        yield return new WaitForSecondsRealtime(seconds);
        if (Time.timeScale == HitStopScale) Time.timeScale = 1f;
    }

    private void SpawnConverge(Vector2 center, Color color, int count, float radius, float life, float size)
    {
        if (piecePrefab == null) return;
        for (int i = 0; i < count; i++)
        {
            Piece piece = GetPiece();
            float angle = Random.Range(0f, Mathf.PI * 2f);
            Vector2 dir = new Vector2(Mathf.Cos(angle), Mathf.Sin(angle));
            float r = radius * Random.Range(0.75f, 1.1f);
            float pieceLife = life * Random.Range(0.8f, 1.1f);
            piece.velocity = -dir * (r / pieceLife);
            piece.maxLife = pieceLife;
            piece.life = pieceLife;
            piece.size = size * Random.Range(0.6f, 1f);
            piece.color = color;
            piece.active = true;
            piece.converge = true;
            piece.transform.position = center + dir * r;
            piece.transform.rotation = Quaternion.Euler(0f, 0f, angle * Mathf.Rad2Deg);
            piece.transform.localScale = Vector3.one * piece.size;
            piece.renderer.color = new Color(color.r, color.g, color.b, 0f);
            piece.transform.gameObject.SetActive(true);
        }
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
            piece.converge = false;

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
            piece.converge = false;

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

            float k = piece.life / piece.maxLife;
            Color c = piece.color;
            if (piece.converge)
            {
                // 寄ってくる粒は速さを保ち、出てくるときと着くときに薄くする
                piece.transform.position += (Vector3)(piece.velocity * dt);
                piece.transform.localScale = Vector3.one * (piece.size * (0.4f + 0.6f * k));
                c.a *= Mathf.Sin(Mathf.PI * (1f - k));
            }
            else
            {
                piece.velocity *= damping;
                piece.transform.position += (Vector3)(piece.velocity * dt);
                piece.transform.localScale = Vector3.one * (piece.size * k);
                c.a *= k;
            }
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
        if (!popBases.TryGetValue(target, out PopBase origin))
        {
            origin.scale = target.localScale;
            origin.hit = target.GetComponent<BoxCollider2D>();
            if (origin.hit != null)
            {
                origin.size = origin.hit.size;
                origin.offset = origin.hit.offset;
            }
            popBases[target] = origin;
        }

        float t = 0f;
        while (t < time)
        {
            if (target == null) yield break;
            t += Time.deltaTime;
            float k = 1f - Mathf.Clamp01(t / time);
            Swell(target, origin, 1f + amount * k * k);
            yield return null;
        }

        if (target != null) Swell(target, origin, 1f);
    }

    /// <summary>
    /// 膨らむのは見た目だけにする。当たりまで広がると、となりに止まっている箱が
    /// 切り替えたばかりのスイッチに触り、すぐ元に戻してしまう（2026-12-31）
    /// </summary>
    private static void Swell(Transform target, PopBase origin, float factor)
    {
        target.localScale = origin.scale * factor;
        if (origin.hit == null) return;
        origin.hit.size = origin.size / factor;
        origin.hit.offset = origin.offset / factor;
    }
}
