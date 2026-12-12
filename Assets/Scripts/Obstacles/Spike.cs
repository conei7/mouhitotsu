using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// 触れると死亡するトゲ
/// </summary>
public class Spike : MonoBehaviour
{
    private static readonly HashSet<Vector2Int> cells = new HashSet<Vector2Int>();
    private Vector2Int cell;

    /// <summary>
    /// トゲのあるマス。CharacterBase がトゲにおおわれた面に立っていないかを見るのに使う
    /// </summary>
    public static bool At(Vector2Int c) => cells.Contains(c);

    private void OnEnable()
    {
        cell = Vector2Int.RoundToInt(transform.position);
        cells.Add(cell);
    }

    private void OnDisable()
    {
        cells.Remove(cell);
    }

    private void OnTriggerEnter2D(Collider2D other)
    {
        if (other.TryGetComponent<CharacterBase>(out var character))
        {
            character.Die();
        }
    }
}
