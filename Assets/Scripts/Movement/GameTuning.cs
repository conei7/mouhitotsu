using UnityEngine;

/// <summary>
/// 調整値をまとめたデータ。Resources/GameTuning.asset を1つ置いて全体で共有する。
/// ジャンプは「何マス跳べるか」で決め、速度はそこから計算する。
/// </summary>
[CreateAssetMenu(menuName = "Mouhitotsu/Game Tuning", fileName = "GameTuning")]
public class GameTuning : ScriptableObject
{
    [Header("ジャンプ（通常重力・マス単位）")]
    [Tooltip("その場ジャンプで届く高さ")]
    public float jumpHeight = 3.3f;
    [Tooltip("ジャンプの頂点までの時間（秒）。短いほどきびきび動く。0.25〜0.45 が目安")]
    public float timeToApex = 0.36f;
    [Tooltip("歩きながら跳んだときに同じ高さへ着地するまでの横の距離")]
    public float jumpDistance = 6.3f;
    [Tooltip("Q/E の斜めジャンプの速さの倍率")]
    public float diagonalJumpBoost = 1.1f;

    [Header("無重力")]
    [Tooltip("無重力で面を蹴ったときの速さ")]
    public float zeroGravityJumpSpeed = 9f;
    [Tooltip("無重力で漂うときの最低速度（遅すぎて止まるのを防ぐ）")]
    public float zeroGravityMinSpeed = 3f;

    [Header("歩き")]
    [Tooltip("Shift を押している間の速度倍率")]
    public float slowMultiplier = 0.25f;

    [Header("入力の救済")]
    [Tooltip("足場を出てからジャンプを受け付ける時間（秒）")]
    public float coyoteTime = 0.1f;
    [Tooltip("着地前のジャンプ入力を覚えておく時間（秒）")]
    public float jumpBufferTime = 0.1f;
    [Tooltip("その場で跳んだ直後に左右を入れても、歩きながら跳んだのと同じ軌道にする時間（秒）")]
    public float jumpSteerTime = 0.1f;
    [Tooltip("立ち止まってから軌道の線を出すまでの時間（秒）。歩いている間は出さない")]
    public float trajectoryDelay = 1f;

    [Header("落下")]
    [Tooltip("重力の向きへ落ちる速さの上限（マス/秒）。1コマで半マス以上進まない値にする")]
    public float maxFallSpeed = 24f;
    [Tooltip("角に少しだけ引っかかったとき、横へずらして通す幅（マス）")]
    public float cornerCorrection = 0.3f;

    [Header("演出")]
    [Tooltip("画面の揺れの強さ。0 で揺れなし")]
    [Range(0f, 1f)] public float screenShake = 1f;
    [Tooltip("重力が変わったときに動きを止める時間（秒）")]
    public float gravityChangePause = 0.1f;
    [Tooltip("ゴールしてから次の場面へ移るまでの時間（秒）。はねる演出が終わる長さにする")]
    public float goalCelebrateTime = 0.8f;
    [Tooltip("ゴールではねる高さ（マス）")]
    public float goalHopHeight = 0.9f;
    [Tooltip("ゴールではねている時間（秒）")]
    public float goalHopTime = 0.34f;
    [Tooltip("やられた瞬間に時間をほぼ止める長さ（実時間の秒）")]
    public float deathHitStop = 0.09f;
    [Tooltip("ゴールに入った瞬間に時間をほぼ止める長さ（実時間の秒）")]
    public float goalHitStop = 0.06f;
    [Tooltip("重力が変わったときに画面を寄せる量。0.04 で4%寄る")]
    [Range(0f, 0.15f)] public float gravityPunch = 0.04f;

    [Header("判定")]
    [Tooltip("面との判定に使うすき間")]
    public float skin = 0.02f;
    [Tooltip("足元に面があるか調べる距離")]
    public float supportProbe = 0.04f;

    /// <summary>
    /// 重力1本ぶんの強さ（マス/秒^2）。スイッチ1個もこの強さを足す。
    /// 高さと頂点までの時間から決まる
    /// </summary>
    public float gravity => 2f * jumpHeight / (timeToApex * timeToApex);

    /// <summary>ジャンプの初速</summary>
    public float JumpSpeed => 2f * jumpHeight / timeToApex;

    /// <summary>歩く速さ。ジャンプの滞空時間で jumpDistance 進む速さにする</summary>
    public float WalkSpeed => jumpDistance / (2f * timeToApex);

    private static GameTuning instance;

    /// <summary>
    /// 共有の調整値。Resources/GameTuning が無ければ既定値で動く
    /// </summary>
    public static GameTuning Instance
    {
        get
        {
            if (instance == null)
            {
                instance = Resources.Load<GameTuning>("GameTuning");
                if (instance == null) instance = CreateInstance<GameTuning>();
            }
            return instance;
        }
    }
}
