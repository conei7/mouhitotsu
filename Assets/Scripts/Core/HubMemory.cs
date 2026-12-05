using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// マップ部屋の仕掛け（重力スイッチ・ボタン）の状態とプレイヤーの場所を、面の扉に入るときに覚える。
/// その面から同じ扉の前へ戻ったときだけ元に戻す。
///
/// 覚えるのはゲームを起動している間だけ。戻したら忘れるので、部屋で R を押したりやられたりすると初めの状態になる。
/// プレイヤーが立っていた場所も覚えて、そこへ戻す。戻った直後の場所と重力は、入る直前と同じになる。
/// 扉の真ん中へ戻すと床から少し浮くので、無重力ではそのまま浮き続けてしまう。
/// 空中で扉に入ったときは覚えない（初めの状態で扉の前に立つ）。
/// 箱のある部屋も覚えない。箱を呼び戻せない所に置いたまま戻ると、先の扉へ行けなくなる（ワールド7の部屋）。
/// 決めた理由は docs/decisions/2026-12-06-マップ部屋の仕掛けを覚える.md
/// </summary>
public static class HubMemory
{
    private sealed class Snapshot
    {
        public int world;
        public int stageNumber;
        public Vector2 player;
        public readonly List<Vector2Int> switchesOn = new List<Vector2Int>();
        public readonly List<Vector2Int> buttonsPressed = new List<Vector2Int>();
    }

    private static Snapshot saved;

    /// <summary>覚えている状態があるか（確認用）</summary>
    public static bool HasSnapshot => saved != null;

    /// <summary>
    /// 今いるマップ部屋の仕掛けの状態を覚える。面の扉に入るときに呼ぶ
    /// </summary>
    public static void Remember(int world, int stageNumber)
    {
        CharacterBase character = Object.FindObjectOfType<CharacterBase>();
        if (character == null || !character.IsGrounded || Object.FindObjectOfType<Box>() != null)
        {
            saved = null;
            return;
        }

        var snapshot = new Snapshot { world = world, stageNumber = stageNumber, player = character.transform.position };
        foreach (GravitySwitch gravitySwitch in Object.FindObjectsOfType<GravitySwitch>())
        {
            if (gravitySwitch.IsOn) snapshot.switchesOn.Add(Cell(gravitySwitch.transform.position));
        }
        foreach (WallButton button in Object.FindObjectsOfType<WallButton>())
        {
            if (button.IsActivated) snapshot.buttonsPressed.Add(Cell(button.transform.position));
        }
        saved = snapshot;
    }

    /// <summary>
    /// 覚えた状態を捨てる
    /// </summary>
    public static void Forget()
    {
        saved = null;
    }

    /// <summary>
    /// マップ部屋を作った直後に呼ぶ。同じワールドの同じ扉の前へ戻ってきたときだけ、覚えた状態に戻す。
    /// 戻しても戻さなくても、覚えた状態はここで捨てる
    /// </summary>
    public static void Restore(Transform container, int world, int returnStage)
    {
        Snapshot snapshot = saved;
        saved = null;
        if (snapshot == null || container == null) return;
        if (snapshot.world != world || snapshot.stageNumber != returnStage || returnStage <= 0) return;

        CharacterBase character = container.GetComponentInChildren<CharacterBase>();
        if (character != null)
        {
            Vector3 at = character.transform.position;
            character.transform.position = new Vector3(snapshot.player.x, snapshot.player.y, at.z);
        }

        foreach (GravitySwitch gravitySwitch in container.GetComponentsInChildren<GravitySwitch>())
        {
            if (snapshot.switchesOn.Contains(Cell(gravitySwitch.transform.position))) gravitySwitch.TurnOnQuietly();
        }
        foreach (WallButton button in container.GetComponentsInChildren<WallButton>())
        {
            if (snapshot.buttonsPressed.Contains(Cell(button.transform.position))) button.PressQuietly();
        }
    }

    private static Vector2Int Cell(Vector3 position)
    {
        // マスの大きさに関係なく同じ場所を見分けられれば足りる
        return new Vector2Int(Mathf.RoundToInt(position.x * 100f), Mathf.RoundToInt(position.y * 100f));
    }
}
