using UnityEngine;

/// <summary>
/// ゴールエリア - プレイヤーがゴールしたか判定
/// </summary>
public class Goal : MonoBehaviour
{
    private void OnTriggerEnter2D(Collider2D other)
    {
        if (other.TryGetComponent<CharacterBase>(out var player))
        {
            if (player.IsInGoal || !player.IsAlive) return;
            player.EnterGoal(transform.position);
            AudioManager.Instance?.PlayGoal();
            // 入った瞬間を一瞬止め、ゴールの色で光らせる（2026-12-22）
            Effects.HitStop(GameTuning.Instance.goalHitStop);
            Atmosphere.Flash(VisualTheme.Instance.goal, 0.22f, 0.45f);
            // 大きさは Pulse が毎コマ決めているので、ふくらませるのも Pulse に頼む
            if (TryGetComponent<Pulse>(out var pulse)) pulse.Kick(0.45f);
            else Effects.Pop(transform, 0.35f, 0.25f);
        }
    }

    private void OnTriggerExit2D(Collider2D other)
    {
        if (other.TryGetComponent<CharacterBase>(out var player))
        {
            player.ExitGoal();
        }
    }
}
