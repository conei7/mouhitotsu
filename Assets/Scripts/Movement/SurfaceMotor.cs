using System.Collections.Generic;
using UnityEngine;

/// <summary>
/// プレイヤーの移動の本体。Unity のコンポーネントではなく、判定と計算だけを持つ。
///
/// ルール:
/// - 合計の重力が押しつけている面に立てる。無重力ならどの面にも立てる。
/// - 立っている間は面をつかむ（滑らない）。面に沿って歩き、角では隣の面へ乗り移る。
/// - 空中では合計の重力をそのまま受ける。空中操作はない。
/// - ジャンプは重力の逆向き（画面の真上）に出る。歩きの勢いは画面の横向きに足すので、
///   坂の向きに関係なく画面上では同じ放物線になる。無重力では立っている面から垂直に出る。
/// </summary>
public sealed class SurfaceMotor
{
    public struct StepEvents
    {
        public bool Jumped;
        public bool Landed;
        public bool LeftSurface;
        /// <summary>着地したときの、面に向かう速さ</summary>
        public float LandingSpeed;
        /// <summary>このコマで角をよけるために横へずらした分。見た目をなめらかにつなぐのに使う</summary>
        public Vector2 Nudge;
    }

    /// <summary>
    /// 空中を進むときに、前のコマから引きつぐこと。予告線も同じものを写して使うので、実際の跳びと同じ結果になる
    /// </summary>
    private struct AirMemory
    {
        // 面を離れてから少しの間、その面の向きを覚えておく（MoveAxis で降り直さないため）
        public Vector2 LeftNormal;
        public int LeftTicks;
        // 角をよけてずらした向き。少しの間、逆へずらし返さない（MoveAxis）
        public Vector2 NudgeSide;
        public int NudgeTicks;

        public void Tick()
        {
            if (LeftTicks > 0) LeftTicks--;
            if (NudgeTicks > 0) NudgeTicks--;
        }
    }

    private static readonly Vector2[] FourDirections = { Vector2.down, Vector2.up, Vector2.left, Vector2.right };

    private readonly ISurfaceWorld world;
    private readonly float half;
    private readonly GameTuning tuning;

    private Vector2 velocity;
    private bool grounded;
    private Vector2 normal = Vector2.up;

    // 猶予は秒ではなくコマ数で数える（秒の引き算だと、刻み幅によって1コマ欠ける）
    private bool jumpQueued;
    private int jumpTicks;
    private float jumpDiagonal;
    // このコマで Shift を押しているか。Q / E の跳びもゆっくり歩きながら跳ぶのと同じにする
    private bool slowNow;
    private int steerTicks;        // その場跳びの直後、左右の入力を受け付ける残りコマ
    private int steerElapsed;      // 跳んでから過ぎたコマ
    private Vector2 steerSide;     // 跳んだときの「横」の向き
    private int coyoteTicks;
    private Vector2 coyoteNormal = Vector2.up;
    private AirMemory air;
    private StepEvents events;

    /// <summary>箱の中心。外から書き換えてよい（リトライなど）</summary>
    public Vector2 Position;

    public Vector2 Velocity => velocity;
    public bool Grounded => grounded;

    /// <summary>立っている面の法線（面から離れる向き）。空中では最後に立っていた面</summary>
    public Vector2 Normal => normal;

    public SurfaceMotor(ISurfaceWorld world, float half, GameTuning tuning)
    {
        this.world = world;
        this.half = half;
        this.tuning = tuning;
    }

    /// <summary>
    /// 空中・静止の状態に戻す
    /// </summary>
    public void Reset(Vector2 position)
    {
        Position = position;
        velocity = Vector2.zero;
        grounded = false;
        normal = Vector2.up;
        jumpQueued = false;
        jumpTicks = 0;
        jumpDiagonal = 0f;
        steerTicks = 0;
        coyoteTicks = 0;
        air = default;
    }

    /// <summary>
    /// ジャンプの入力を受け付ける。diagonal は -1（左斜め）/ 0 / 1（右斜め）。
    /// 着地の少し前に押しても、着地と同時に跳ぶ
    /// </summary>
    public void QueueJump(float diagonal)
    {
        jumpQueued = true;
        jumpDiagonal = diagonal;
    }

    private static int Ticks(float seconds, float dt)
    {
        return Mathf.Max(1, Mathf.RoundToInt(seconds / dt));
    }

    /// <summary>
    /// 1ステップ進める。move は -1〜1 の左右入力、gravity は合計の重力
    /// </summary>
    public StepEvents Step(float move, bool slow, Vector2 gravity, float dt)
    {
        events = default;
        gravity = CleanGravity(gravity);
        float walk = WalkVelocity(move, slow);
        slowNow = slow;

        if (jumpQueued)
        {
            jumpQueued = false;
            jumpTicks = Ticks(tuning.jumpBufferTime, dt);
        }

        if (grounded)
        {
            StepGrounded(walk, gravity, dt);
        }
        else
        {
            StepAirborne(walk, gravity, dt);
        }

        if (jumpTicks > 0) jumpTicks--;
        if (coyoteTicks > 0) coyoteTicks--;
        air.Tick();
        return events;
    }

    /// <summary>
    /// 今ジャンプしたらどこへ飛ぶかを計算する。points に軌道を入れ、着地するなら true。
    /// 途中で重力が変わる場合（スイッチを通るなど）は反映しない
    /// </summary>
    public bool PredictJump(float move, bool slow, float diagonal, Vector2 gravity, float dt, int maxSteps,
        List<Vector2> points, out Vector2 landNormal)
    {
        points.Clear();
        landNormal = Vector2.zero;
        if (!grounded) return false;

        gravity = CleanGravity(gravity);
        Vector2 pos = Position;
        Vector2 vel = LaunchVelocity(normal, WalkVelocity(move, slow), diagonal, gravity);

        AirMemory memory = air;
        memory.Tick();      // 跳ぶコマの分

        points.Add(pos);
        for (int i = 0; i < maxSteps; i++)
        {
            if (gravity == Vector2.zero) vel = ApplyMinSpeed(vel);
            bool landed = AirMove(ref pos, ref vel, ref memory, gravity, dt, out landNormal, out _);
            memory.Tick();
            points.Add(pos);
            if (landed) return true;
        }
        return false;
    }

    /// <summary>
    /// その法線の面に立てるか。重力が押しつけている面だけ立てる。無重力ならどの面でも立てる
    /// </summary>
    public static bool Standable(Vector2 surfaceNormal, Vector2 gravity)
    {
        if (gravity == Vector2.zero) return true;
        return Vector2.Dot(gravity, surfaceNormal) < -0.01f;
    }

    // ---------------------------------------------------------------- 接地中

    private void StepGrounded(float walk, Vector2 gravity, float dt)
    {
        Vector2 tangent = new Vector2(normal.y, -normal.x);

        // 重力が変わって立てなくなった、または足元の面が消えた
        if (!Standable(normal, gravity) || !Supported(Position, normal))
        {
            LeaveSurface(Vector2.zero, false, dt);
            return;
        }

        if (jumpTicks > 0)
        {
            Jump(normal, walk, gravity);
            return;
        }

        if (walk == 0f) return;

        Vector2 dir = tangent * Mathf.Sign(walk);
        float dist = Mathf.Abs(walk) * dt;

        if (Cast(Position, dir, dist, out float travel, out Vector2 hitNormal))
        {
            // 内側の角: 前の面に当たった。立てる面ならそのまま乗り移る
            Position += dir * travel;
            if (Standable(hitNormal, gravity)) normal = hitNormal;
            return;
        }

        Vector2 start = Position;
        Position += dir * dist;
        if (Supported(Position, normal)) return;

        // 外側の角: 足場の端を越えた。側面が立てる面なら回り込む
        // 無重力では回り込まず、歩いた勢いのまま放り出す（2026-12-03 に決めた。回り込むと無重力が強すぎる）
        Vector2 sideNormal = dir;
        if (gravity != Vector2.zero && Standable(sideNormal, gravity))
        {
            Vector2 probe = Position - normal * (tuning.skin + 0.03f);
            if (Cast(probe, -sideNormal, dist + 0.05f, out float back, out Vector2 backNormal)
                && Vector2.Dot(backNormal, sideNormal) > 0.5f)
            {
                Position = probe - sideNormal * back;
                normal = sideNormal;
                return;
            }
        }

        // 回り込めない: 歩いていた勢いのまま面を離れる。少しの間はまだ跳べる。無重力ではそのまままっすぐ飛ぶ。
        // 離れるのは足場の端ちょうど。コマの残りの時間は捨て、次のコマの頭から落ち始める。
        // 1コマ進めた位置から落とすと、落ち始めが端から最大1コマぶん先にばらつき、着地点もばらつく。
        // 残りの時間を空中で進めても、落ち始めとコマの区切りがずれるので着地点はばらつく（2026-12-03 に測った）
        Position = start + dir * EdgeDistance(start, dir, dist);
        LeaveSurface(dir * Mathf.Abs(walk), true, dt);
    }

    /// <summary>
    /// start から dir へ進んで、足場の支えが切れるまでの距離。0 では支えがあり、dist では無いこと。
    /// 二分探索で求める。どこから歩いても、離れる位置と端との差は 0.00001 マス未満になる
    /// </summary>
    private float EdgeDistance(Vector2 start, Vector2 dir, float dist)
    {
        float lo = 0f;
        float hi = dist;
        for (int i = 0; i < EdgeSearchSteps; i++)
        {
            float mid = (lo + hi) * 0.5f;
            if (Supported(start + dir * mid, normal)) lo = mid;
            else hi = mid;
        }
        return hi;
    }

    private const int EdgeSearchSteps = 16;

    private void Jump(Vector2 fromNormal, float walk, Vector2 gravity)
    {
        // 重力があるときの Q / E は、その向きへ歩きながら跳ぶのと同じ軌道にする（2026-12-06）。
        // 立ち止まっているときの予告線（向いている側の線）と同じになり、歩きながら跳べる所より遠くへは行かない
        // Shift を押していればゆっくり歩きながら跳ぶのと同じ。立ち止まって Shift を押したときの予告線と合わせる（2026-12-18）
        // 無重力でも Shift を押していれば同じにする。押していなければ45度へ飛び出す（2026-12-26）
        bool likeWalking = jumpDiagonal != 0f && (gravity != Vector2.zero || slowNow);
        if (likeWalking) walk = WalkVelocity(Mathf.Sign(jumpDiagonal), slowNow);

        velocity = LaunchVelocity(fromNormal, walk, likeWalking ? 0f : jumpDiagonal, gravity);
        grounded = false;

        // その場で真上へ跳んだときは、少しの間だけ左右の入力を待つ。斜めジャンプは対象にしない
        bool diagonalJump = jumpDiagonal != 0f;
        steerTicks = (walk == 0f && !diagonalJump) ? Ticks(tuning.jumpSteerTime, 0.02f) : 0;
        steerElapsed = 0;
        Vector2 up = gravity == Vector2.zero ? fromNormal : -gravity.normalized;
        steerSide = new Vector2(up.y, -up.x);
        jumpTicks = 0;
        coyoteTicks = 0;
        events.Jumped = true;
        events.LeftSurface = true;
    }

    private Vector2 LaunchVelocity(Vector2 fromNormal, float walk, float diagonal, Vector2 gravity)
    {
        Vector2 up;
        float speed;
        if (gravity == Vector2.zero)
        {
            up = fromNormal;
            speed = tuning.zeroGravityJumpSpeed;
        }
        else
        {
            up = -gravity.normalized;
            speed = tuning.JumpSpeed;
        }

        Vector2 side = new Vector2(up.y, -up.x);
        // 45度に飛ばすのは無重力で Shift を押していないときだけ。ほかの Q / E は Jump で歩きながら跳ぶ形に直してある
        bool useDiagonal = diagonal != 0f && gravity == Vector2.zero;
        Vector2 launch = useDiagonal
            ? (up + side * diagonal).normalized * (speed * tuning.diagonalJumpBoost)
            : up * speed + side * walk;

        // 急な坂の上り側へ跳ぶと面にめり込む向きになるので、必ず面から離れるようにする
        const float minOutward = 1f;
        float outward = Vector2.Dot(launch, fromNormal);
        if (outward < minOutward) launch += fromNormal * (minOutward - outward);

        return launch;
    }

    // ---------------------------------------------------------------- 空中

    private void StepAirborne(float walk, Vector2 gravity, float dt)
    {
        // コヨーテタイム: 足場を歩いて出た直後はまだ跳べる
        if (jumpTicks > 0 && coyoteTicks > 0)
        {
            Jump(coyoteNormal, walk, gravity);
        }

        if (gravity == Vector2.zero)
        {
            if (velocity.magnitude < 0.05f)
            {
                // ほぼ止まっている: 触れている面があればそこに立つ
                foreach (Vector2 toward in FourDirections)
                {
                    if (Supported(Position, -toward))
                    {
                        Land(-toward, 0f);
                        return;
                    }
                }
            }
            else
            {
                velocity = ApplyMinSpeed(velocity);
            }
        }

        if (steerTicks > 0)
        {
            if (walk != 0f)
            {
                // 跳んだ直後に左右が入った。歩きながら跳んだときの軌道へ乗せる。
                // 速さを足し、跳んでから今までに進んでいたはずのぶんも横へ動かす
                velocity += steerSide * walk;
                Vector2 scratch = velocity;
                MoveAxis(ref Position, ref scratch, ref air, steerSide * (walk * steerElapsed * dt), gravity, out _, out _);
                steerTicks = 0;
            }
            else
            {
                steerTicks--;
                steerElapsed++;
            }
        }

        Vector2 before = velocity;
        if (AirMove(ref Position, ref velocity, ref air, gravity, dt, out Vector2 landNormal, out events.Nudge))
        {
            Land(landNormal, Mathf.Abs(Vector2.Dot(before + gravity * dt, landNormal)));
        }
    }

    private Vector2 ApplyMinSpeed(Vector2 vel)
    {
        float speed = vel.magnitude;
        if (speed >= 0.05f && speed < tuning.zeroGravityMinSpeed)
        {
            return vel / speed * tuning.zeroGravityMinSpeed;
        }
        return vel;
    }

    /// <summary>
    /// 空中の1ステップ。立てる面に当たったら true を返し、landNormal にその面を入れる
    /// </summary>
    private bool AirMove(ref Vector2 pos, ref Vector2 vel, ref AirMemory memory, Vector2 gravity, float dt,
        out Vector2 landNormal, out Vector2 nudge)
    {
        vel += gravity * dt;

        // 重力の向きへ落ちる速さに上限を付ける。速すぎると読めず、薄い床を抜けやすい
        if (gravity != Vector2.zero)
        {
            Vector2 down = gravity.normalized;
            float falling = Vector2.Dot(vel, down);
            if (falling > tuning.maxFallSpeed) vel -= down * (falling - tuning.maxFallSpeed);
        }

        Vector2 delta = vel * dt;

        if (MoveAxis(ref pos, ref vel, ref memory, new Vector2(delta.x, 0f), gravity, out landNormal, out nudge)) return true;
        bool landed = MoveAxis(ref pos, ref vel, ref memory, new Vector2(0f, delta.y), gravity, out landNormal, out Vector2 second);
        nudge += second;
        return landed;
    }

    private bool MoveAxis(ref Vector2 pos, ref Vector2 vel, ref AirMemory memory, Vector2 delta, Vector2 gravity,
        out Vector2 landNormal, out Vector2 nudge)
    {
        nudge = Vector2.zero;
        landNormal = Vector2.zero;
        float dist = delta.magnitude;
        if (dist < 1e-6f) return false;

        Vector2 dir = delta / dist;
        if (!Cast(pos, dir, dist, out float travel, out Vector2 hitNormal))
        {
            pos += delta;
            return false;
        }

        // 離れたばかりの面に、動かないまま当たったときは降りない。面の端ちょうどで離れると、
        // 実機の当たり（Physics2D）は角を0.01ほど太く見るので、重力が押しつける向きにまだ元の面が当たる。
        // そこで降りると、次のコマでまた支えが無くて離れ、同じ所で止まり続ける（2026-12-22、7-2 の縦穴の下をゆっくり歩いたとき）。
        // 計算（stage.py）は角を太く見ないので、ここへは来ない
        bool regrab = memory.LeftTicks > 0 && travel < RegrabTravel && Vector2.Dot(hitNormal, memory.LeftNormal) > 0.5f;

        if (Standable(hitNormal, gravity) && !regrab)
        {
            pos += dir * travel;
            landNormal = hitNormal;
            return true;
        }

        if (regrab)
        {
            pos += dir * travel;
            return false;
        }

        // 立てない面の角に少しだけ引っかかった場合は、横へずらして通す。
        // よけたばかりの角へ戻る向きの動きでは、ずらさない。縦の動きで横へよけた体を、次の横の動きが縦へよけ返すと、
        // 2つが引っぱり合って角の前で細かく震える（2026-12-24）。先によけたほうを通し、もう片方は面に沿って進める
        if (memory.NudgeTicks > 0 && Vector2.Dot(dir, memory.NudgeSide) < -0.5f)
        {
            memory.NudgeTicks = NudgeTicks + 1;
        }
        else if (TryCornerCorrection(ref pos, dir, dist, out nudge))
        {
            memory.NudgeSide = nudge.normalized;
            memory.NudgeTicks = NudgeTicks + 1;   // このコマの終わりに1つ減る
            return false;
        }

        // 立てない面: 沿って進む。
        // 重力がその面から引き離す向きなら、当たった向きの速度を消す（天井に頭を打つ）。
        // 重力と平行な面（ふつうの重力での壁）は、上がっている間だけ横の速さを残す。
        // 段差に突き当たったまま跳んでも、段差の高さを越えたところでそのまま前へ進める。
        // 落ちている間に壁へ当たったら、横の速さを消す。壁が途切れた後にまた横へ動き出すと不自然なため。
        pos += dir * travel;
        float away = Vector2.Dot(gravity, hitNormal);
        bool falling = Vector2.Dot(vel, gravity) > 0f;
        if (away > 0.01f || (Mathf.Abs(away) <= 0.01f && falling)) vel -= Vector2.Dot(vel, hitNormal) * hitNormal;
        return false;
    }

    /// <summary>
    /// 進む向きに対して横へ少しずらせば通れるなら、ずらして進める
    /// </summary>
    private bool TryCornerCorrection(ref Vector2 pos, Vector2 dir, float dist, out Vector2 nudge)
    {
        nudge = Vector2.zero;
        float max = tuning.cornerCorrection;
        if (max <= 0f) return false;

        Vector2 side = new Vector2(dir.y, -dir.x);
        for (float offset = 0.1f; offset <= max + 1e-4f; offset += 0.1f)
        {
            for (int sign = -1; sign <= 1; sign += 2)
            {
                Vector2 shift = side * sign;
                if (Cast(pos, shift, offset, out _, out _)) continue;          // 横へずらせない
                Vector2 candidate = pos + shift * offset;
                if (Cast(candidate, dir, dist, out _, out _)) continue;        // ずらしても通れない
                pos = candidate + dir * dist;
                nudge = shift * offset;
                return true;
            }
        }
        return false;
    }

    private void Land(Vector2 surfaceNormal, float speed)
    {
        grounded = true;
        normal = surfaceNormal;
        velocity = Vector2.zero;
        coyoteTicks = 0;
        events.Landed = true;
        events.LandingSpeed = speed;
    }

    // 離れたばかりの面へ降り直さないと見る、動いた長さの上限と、離れてからのコマ数
    private const float RegrabTravel = 0.005f;
    private const int RegrabTicks = 3;

    // 角をよけた後、よけ返さないコマ数。角に触れている間は数え直す
    private const int NudgeTicks = 3;

    private void LeaveSurface(Vector2 leaveVelocity, bool allowCoyote, float dt)
    {
        grounded = false;
        velocity = leaveVelocity;
        events.LeftSurface = true;
        air.LeftNormal = normal;
        air.LeftTicks = RegrabTicks + 1;   // このコマの終わりに1つ減る
        if (allowCoyote)
        {
            // このコマの終わりに1つ減るので、1つ多く入れておく
            coyoteTicks = Ticks(tuning.coyoteTime, dt) + 1;
            coyoteNormal = normal;
        }
    }

    // ---------------------------------------------------------------- 判定

    private float WalkVelocity(float move, bool slow)
    {
        return move * tuning.WalkSpeed * (slow ? tuning.slowMultiplier : 1f);
    }

    private static Vector2 CleanGravity(Vector2 gravity)
    {
        return gravity.sqrMagnitude < 0.01f ? Vector2.zero : gravity;
    }

    private bool Supported(Vector2 pos, Vector2 surfaceNormal)
    {
        return Cast(pos, -surfaceNormal, tuning.supportProbe, out _, out Vector2 hitNormal)
            && Vector2.Dot(hitNormal, surfaceNormal) > 0.5f;
    }

    /// <summary>
    /// 少し小さい箱で調べ、その分だけ手前で止める。面に沿って動くときに継ぎ目へ引っかからない
    /// </summary>
    private bool Cast(Vector2 origin, Vector2 dir, float dist, out float travel, out Vector2 hitNormal)
    {
        float skin = tuning.skin;
        if (!world.BoxCast(origin, half - skin, dir, dist + skin, out float hitDistance, out hitNormal))
        {
            travel = dist;
            return false;
        }

        travel = Mathf.Max(0f, hitDistance - skin);
        return true;
    }
}
