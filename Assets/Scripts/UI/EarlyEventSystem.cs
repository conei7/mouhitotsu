using UnityEngine;
using UnityEngine.EventSystems;

/// <summary>
/// ほかのスクリプトより先に指とマウスを読む EventSystem。
/// 画面上のボタンを押したコマで、そのままプレイヤーが動く（前は必ず1コマ遅れていた。2026-12-28）
/// </summary>
[DefaultExecutionOrder(-1000)]
public class EarlyEventSystem : EventSystem
{
}
