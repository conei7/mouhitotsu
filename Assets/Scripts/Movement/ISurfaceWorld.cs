using UnityEngine;

/// <summary>
/// 移動の判定が見る「世界」。本番は Physics2D、テストはタイルの配列で実装する
/// </summary>
public interface ISurfaceWorld
{
    /// <summary>
    /// 一辺 2*half の軸に平行な箱を origin から direction（上下左右のどれか）へ distance 動かす。
    /// 進む向きをふさぐ面に当たったら true。hitDistance は当たるまでの距離、hitNormal は面の法線（上下左右）
    /// </summary>
    bool BoxCast(Vector2 origin, float half, Vector2 direction, float distance, out float hitDistance, out Vector2 hitNormal);
}
