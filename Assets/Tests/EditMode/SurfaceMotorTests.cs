using System.Collections.Generic;
using NUnit.Framework;
using UnityEngine;

/// <summary>
/// テスト用の世界。'#' を1x1の壁として扱う。タイルの中心は整数座標、下の行が y=0。
/// 'T' 'U' '[' ']' は一方通行の足場（OneWay の決まりで当たる）
/// </summary>
public sealed class TileWorld : ISurfaceWorld
{
    private readonly HashSet<Vector2Int> solid = new HashSet<Vector2Int>();
    private readonly Dictionary<Vector2Int, Vector2> oneWay = new Dictionary<Vector2Int, Vector2>();

    public TileWorld(string map)
    {
        string[] lines = map.Replace("\r", "").Split('\n');
        for (int row = 0; row < lines.Length; row++)
        {
            int y = lines.Length - 1 - row;
            for (int x = 0; x < lines[row].Length; x++)
            {
                if (lines[row][x] == '#') solid.Add(new Vector2Int(x, y));
                else if (OneWay.TryGetFace(lines[row][x], out Vector2 face)) oneWay[new Vector2Int(x, y)] = face;
            }
        }
    }

    public bool Overlaps(Vector2 center, float half)
    {
        foreach (Vector2Int t in solid)
        {
            if (Mathf.Abs(center.x - t.x) < half + 0.5f - 1e-4f && Mathf.Abs(center.y - t.y) < half + 0.5f - 1e-4f)
            {
                return true;
            }
        }
        return false;
    }

    public bool BoxCast(Vector2 origin, float half, Vector2 direction, float distance, out float hitDistance, out Vector2 hitNormal)
    {
        hitDistance = distance;
        hitNormal = Vector2.zero;

        int axis = Mathf.Abs(direction.x) > 0.5f ? 0 : 1;
        int other = 1 - axis;
        float sign = direction[axis];
        float lead = origin[axis] + sign * half;
        float trail = origin[axis] - sign * half;

        bool found = false;
        float best = float.MaxValue;
        foreach (Vector2Int tile in Tiles())
        {
            Vector2 t = tile;
            if (Mathf.Abs(origin[other] - t[other]) >= half + 0.5f - 1e-6f) continue;
            if (oneWay.TryGetValue(tile, out Vector2 face)
                && !OneWay.Blocks(face, Vector2.Dot(t, face) + 0.5f, origin, half, direction)) continue;

            float gap = (t[axis] - sign * 0.5f - lead) * sign;
            float far = (t[axis] + sign * 0.5f - trail) * sign;
            if (far <= 1e-6f) continue;   // すでに通り過ぎている
            if (gap > distance) continue;

            float d = Mathf.Max(gap, 0f);
            if (d < best)
            {
                best = d;
                found = true;
            }
        }

        if (!found) return false;
        hitDistance = best;
        hitNormal = -direction;
        return true;
    }

    private IEnumerable<Vector2Int> Tiles()
    {
        foreach (Vector2Int t in solid) yield return t;
        foreach (Vector2Int t in oneWay.Keys) yield return t;
    }
}

public class SurfaceMotorTests
{
    // 床は y=0 の行。左の壁 x=0、右の壁 x=25、天井 y=13。
    // 浮き足場は x=7..10, y=6。段差は x=18..19, y=1..3。
    private const string Map =
        "##########################\n" +
        "#                        #\n" +
        "#                        #\n" +
        "#                        #\n" +
        "#                        #\n" +
        "#                        #\n" +
        "#                        #\n" +
        "#      ####              #\n" +
        "#                        #\n" +
        "#                        #\n" +
        "#                 ##     #\n" +
        "#                 ##     #\n" +
        "#                 ##     #\n" +
        "##########################";

    private const float Dt = 0.02f;
    private const float Half = 0.4f;
    private const float FloorY = 0.9f; // 床の上面 0.5 + 箱の半分 0.4

    private GameTuning tuning;
    private TileWorld world;
    private SurfaceMotor motor;

    private Vector2 Down => Vector2.down * tuning.gravity;
    private Vector2 DownRight => new Vector2(1f, -1f) * tuning.gravity;

    [SetUp]
    public void SetUp()
    {
        tuning = ScriptableObject.CreateInstance<GameTuning>();
        world = new TileWorld(Map);
        motor = new SurfaceMotor(world, Half, tuning);
        motor.Reset(new Vector2(6f, 1f));
    }

    [TearDown]
    public void TearDown()
    {
        Object.DestroyImmediate(tuning);
    }

    private SurfaceMotor.StepEvents Step(float move, Vector2 gravity)
    {
        SurfaceMotor.StepEvents e = motor.Step(move, false, gravity, Dt);
        Assert.IsFalse(world.Overlaps(motor.Position, Half - tuning.skin),
            $"壁にめり込んだ: {motor.Position}");
        return e;
    }

    private void Steps(int count, float move, Vector2 gravity)
    {
        for (int i = 0; i < count; i++) Step(move, gravity);
    }

    /// <summary>着地するまで進める。着地しなければ失敗</summary>
    private void StepUntilLanded(float move, Vector2 gravity, int maxSteps = 500)
    {
        for (int i = 0; i < maxSteps; i++)
        {
            if (Step(move, gravity).Landed) return;
        }
        Assert.Fail("着地しなかった");
    }

    [Test]
    public void 落ちて床に着地する()
    {
        Steps(50, 0f, Down);

        Assert.IsTrue(motor.Grounded);
        Assert.AreEqual(Vector2.up, motor.Normal);
        Assert.AreEqual(FloorY, motor.Position.y, 0.03f);
    }

    [Test]
    public void 通常重力では壁に上がれない()
    {
        Steps(300, -1f, Down);

        Assert.IsTrue(motor.Grounded);
        Assert.AreEqual(Vector2.up, motor.Normal);
        Assert.AreEqual(0.9f, motor.Position.x, 0.03f);
        Assert.AreEqual(FloorY, motor.Position.y, 0.03f);
    }

    [Test]
    public void その場ジャンプは決めた高さまで届く()
    {
        Steps(50, 0f, Down);
        float startY = motor.Position.y;

        motor.QueueJump(0f);
        float maxY = startY;
        for (int i = 0; i < 200; i++)
        {
            bool landed = Step(0f, Down).Landed;
            maxY = Mathf.Max(maxY, motor.Position.y);
            if (landed) break;
        }

        Assert.AreEqual(tuning.jumpHeight, maxY - startY, 0.2f);
        Assert.IsTrue(motor.Grounded);
    }

    [Test]
    public void 歩きながらのジャンプは決めた距離だけ進む()
    {
        Steps(50, 0f, Down);
        Steps(10, 1f, Down);
        float startX = motor.Position.x;

        motor.QueueJump(0f);
        StepUntilLanded(1f, Down);

        Assert.AreEqual(tuning.jumpDistance, motor.Position.x - startX, 0.35f);
        Assert.AreEqual(FloorY, motor.Position.y, 0.03f);
    }

    [Test]
    public void Shiftを押したままのEはゆっくり歩きながら跳ぶのと同じ距離だけ進む()
    {
        Steps(50, 0f, Down);

        // Shift を押して E: 左右は押していない
        float startX = motor.Position.x;
        motor.QueueJump(1f);
        bool landed = false;
        for (int i = 0; i < 500 && !landed; i++) landed = motor.Step(0f, true, Down, Dt).Landed;
        Assert.IsTrue(landed);
        float diagonal = motor.Position.x - startX;

        // Shift を押して右を押しながら跳ぶ
        for (int i = 0; i < 50; i++) motor.Step(0f, true, Down, Dt);
        startX = motor.Position.x;
        motor.QueueJump(0f);
        landed = false;
        for (int i = 0; i < 500 && !landed; i++) landed = motor.Step(1f, true, Down, Dt).Landed;
        Assert.IsTrue(landed);
        float walking = motor.Position.x - startX;

        Assert.AreEqual(walking, diagonal, 0.05f);
        Assert.Less(diagonal, tuning.jumpDistance * 0.5f, "Shift を押しているのに普通の距離を跳んだ");
    }

    [Test]
    public void 無重力でShiftを押したままのEはゆっくり歩きながら跳ぶのと同じ向きへ飛ぶ([Values(1f, -1f)] float side)
    {
        Steps(50, 0f, Down);
        Steps(5, 0f, Vector2.zero);
        Assert.IsTrue(motor.Grounded);

        // Shift を押して Q / E: 左右は押していない
        Vector2 start = motor.Position;
        motor.QueueJump(side);
        motor.Step(0f, true, Vector2.zero, Dt);
        Vector2 diagonal = motor.Velocity;
        Assert.IsFalse(motor.Grounded);

        // Shift を押して左右を押しながら跳ぶ
        motor.Reset(start);
        Steps(50, 0f, Down);
        Steps(5, 0f, Vector2.zero);
        motor.QueueJump(0f);
        motor.Step(side, true, Vector2.zero, Dt);
        Vector2 walking = motor.Velocity;
        Assert.IsFalse(motor.Grounded);

        Assert.AreEqual(walking.x, diagonal.x, 0.01f);
        Assert.AreEqual(walking.y, diagonal.y, 0.01f);
        Assert.Greater(diagonal.x * side, 0f, "押した側へ飛ぶはず");
        Assert.Less(Mathf.Abs(diagonal.x), diagonal.y * 0.5f, "Shift を押しているのに45度へ飛んだ");
    }

    [Test]
    public void 空中では左右入力が効かない()
    {
        Steps(50, 0f, Down);
        motor.QueueJump(0f);
        Step(0f, Down);
        Steps(8, 0f, Down);          // 跳んだ直後の0.1秒は左右を受け付けるので、それを過ぎてから入れる
        StepUntilLanded(1f, Down);

        Assert.AreEqual(6f, motor.Position.x, 0.01f);
    }

    [Test]
    public void 斜め重力では右を押し続けると段差と右の壁を上がる()
    {
        Steps(400, 1f, DownRight);

        Assert.IsTrue(motor.Grounded);
        Assert.AreEqual(Vector2.left, motor.Normal);
        Assert.AreEqual(24.1f, motor.Position.x, 0.03f);
        Assert.Greater(motor.Position.y, 8f);
    }

    [Test]
    public void 斜め重力のその場ジャンプは同じ場所に戻る()
    {
        motor.Reset(new Vector2(10f, 1f));
        Steps(50, 0f, DownRight);
        Assert.IsTrue(motor.Grounded);
        Vector2 start = motor.Position;

        motor.QueueJump(0f);
        Step(0f, DownRight);
        StepUntilLanded(0f, DownRight);

        Assert.AreEqual(start.x, motor.Position.x, 0.2f);
        Assert.AreEqual(start.y, motor.Position.y, 0.05f);
    }

    [Test]
    public void 無重力で足場の端まで歩くと放り出されて向かいの壁に立つ()
    {
        // 2026-12-03 に、無重力の角は回り込まずに放り出す動きへ戻した
        motor.Reset(new Vector2(8.5f, 6.9f));
        Step(1f, Vector2.zero);
        Assert.IsTrue(motor.Grounded);

        bool left = false;
        for (int i = 0; i < 300 && !(left && motor.Grounded); i++)
        {
            Step(1f, Vector2.zero);
            if (!motor.Grounded) left = true;
            if (motor.Grounded) Assert.AreNotEqual(Vector2.right, motor.Normal, $"足場の右の面へ回り込んだ: {motor.Position}");
        }

        Assert.IsTrue(left, "足場の端で面を離れるはず");
        Assert.IsTrue(motor.Grounded, "右の壁に着くはず");
        Assert.AreEqual(Vector2.left, motor.Normal);
        Assert.AreEqual(24.1f, motor.Position.x, 0.03f);
        Assert.AreEqual(6.9f, motor.Position.y, 0.03f, "無重力なので高さは変わらない");
    }

    [Test]
    public void 無重力のジャンプはまっすぐ飛んで向かいの面に立つ()
    {
        Steps(50, 0f, Down);
        Steps(5, 0f, Vector2.zero);
        Assert.IsTrue(motor.Grounded);

        motor.QueueJump(0f);
        Step(0f, Vector2.zero);
        StepUntilLanded(0f, Vector2.zero);

        Assert.AreEqual(6f, motor.Position.x, 0.01f);
        Assert.AreEqual(Vector2.down, motor.Normal);
        Assert.AreEqual(12.1f, motor.Position.y, 0.03f);
    }

    [Test]
    public void 足場を出た直後はまだ跳べる()
    {
        motor.Reset(new Vector2(10f, 6.9f));
        Steps(5, 0f, Down);
        Assert.IsTrue(motor.Grounded);

        bool left = false;
        for (int i = 0; i < 100 && !left; i++) left = Step(1f, Down).LeftSurface;
        Assert.IsTrue(left);
        Assert.IsFalse(motor.Grounded);

        Steps(2, 1f, Down);
        motor.QueueJump(0f);
        Assert.IsTrue(Step(1f, Down).Jumped);
    }

    [Test]
    public void 足場を出てしばらく経つと跳べない()
    {
        motor.Reset(new Vector2(10f, 6.9f));
        Steps(5, 0f, Down);

        bool left = false;
        for (int i = 0; i < 100 && !left; i++) left = Step(1f, Down).LeftSurface;
        Assert.IsTrue(left);

        Steps(10, 1f, Down);
        motor.QueueJump(0f);
        Assert.IsFalse(Step(1f, Down).Jumped);
    }

    [Test]
    public void 着地の少し前に押したジャンプは着地と同時に出る()
    {
        motor.Reset(new Vector2(6f, 1.2f));
        bool jumped = false;
        for (int i = 0; i < 60 && !jumped; i++)
        {
            motor.QueueJump(0f); // 押しっぱなしではなく、毎ステップ直前に押した状態を再現
            SurfaceMotor.StepEvents e = Step(0f, Down);
            jumped = e.Jumped;
        }
        Assert.IsTrue(jumped);
    }

    [Test]
    public void 予告した着地点と実際の着地点が一致する()
    {
        Steps(50, 0f, Down);
        Steps(10, 1f, Down);

        var points = new List<Vector2>();
        bool lands = motor.PredictJump(1f, false, 0f, Down, Dt, 300, points, out Vector2 predictedNormal);
        Assert.IsTrue(lands);
        Vector2 predicted = points[points.Count - 1];

        motor.QueueJump(0f);
        Step(1f, Down);
        StepUntilLanded(1f, Down);

        Assert.AreEqual(predicted.x, motor.Position.x, 0.01f);
        Assert.AreEqual(predicted.y, motor.Position.y, 0.01f);
        Assert.AreEqual(predictedNormal, motor.Normal);
    }

    [Test]
    public void 天井の角に少しだけ当たったジャンプは横へずれて通る()
    {
        // 低い出っ張り（x=3..4, y=3）の左端に、箱の右端が 0.2 だけかかる位置から跳ぶ
        const string cornerMap =
            "#######\n" +
            "#     #\n" +
            "#  ## #\n" +
            "#     #\n" +
            "#     #\n" +
            "#######";
        var cornerWorld = new TileWorld(cornerMap);
        var m = new SurfaceMotor(cornerWorld, Half, tuning);
        m.Reset(new Vector2(2.3f, 1f));
        for (int i = 0; i < 30; i++) m.Step(0f, false, Down, Dt);
        Assert.IsTrue(m.Grounded);

        m.QueueJump(0f);
        float maxY = 0f;
        for (int i = 0; i < 200; i++)
        {
            bool landed = m.Step(0f, false, Down, Dt).Landed;
            maxY = Mathf.Max(maxY, m.Position.y);
            Assert.IsFalse(cornerWorld.Overlaps(m.Position, Half - tuning.skin));
            if (landed) break;
        }

        // 出っ張りの下面（y=2.5）で止まらず、横をすり抜けて上まで届く
        Assert.Greater(maxY, 3f);
        Assert.Less(m.Position.x, 2.3f);
        Assert.Greater(m.Position.x, 1.9f);
    }

    [Test]
    public void 落ちている間に壁へ当たると横の速さが消える()
    {
        // 左の足場（x=1..2, y=3）から右へ跳ぶ。宙に浮いた柱（x=7, y=2..6）の左の面に、落ちながら当たる。
        // 柱の下は空いている。横の速さが残っていると、柱の下を抜けた後にまた右へ進んでしまう
        const string pillarMap =
            "############\n" +
            "#          #\n" +
            "#          #\n" +
            "#      #   #\n" +
            "#      #   #\n" +
            "#      #   #\n" +
            "###    #   #\n" +
            "#      #   #\n" +
            "#          #\n" +
            "############";
        var pillarWorld = new TileWorld(pillarMap);
        var m = new SurfaceMotor(pillarWorld, Half, tuning);
        m.Reset(new Vector2(1.5f, 4f));
        for (int i = 0; i < 30; i++) m.Step(0f, false, Down, Dt);
        Assert.IsTrue(m.Grounded);

        m.QueueJump(0f);
        for (int i = 0; i < 300; i++)
        {
            m.Step(1f, false, Down, Dt);
            if (m.Grounded && m.Position.y < 2f) break;
        }

        Assert.IsTrue(m.Grounded);
        Assert.AreEqual(FloorY, m.Position.y, 0.03f);
        Assert.AreEqual(6.1f, m.Position.x, 0.05f, "柱の左の面の真下に降りるはず");
    }

    [Test]
    public void 段差に突き当たったまま跳ぶと段差を越える()
    {
        // 1マスの段差（x=4, y=1）へ歩いて突き当たり、右を押したまま跳ぶ
        const string stepMap =
            "########\n" +
            "#      #\n" +
            "#      #\n" +
            "#      #\n" +
            "#      #\n" +
            "#   #  #\n" +
            "########";
        var stepWorld = new TileWorld(stepMap);
        var m = new SurfaceMotor(stepWorld, Half, tuning);
        m.Reset(new Vector2(2f, 1f));
        for (int i = 0; i < 100; i++) m.Step(1f, false, Down, Dt);
        Assert.IsTrue(m.Grounded);
        Assert.AreEqual(3.1f, m.Position.x, 0.03f, "段差の手前で止まっているはず");

        // 予告も同じ動きを見せる
        List<Vector2> preview = new List<Vector2>();
        bool predicted = m.PredictJump(1f, false, 0f, Down, Dt, 300, preview, out Vector2 predictedNormal);

        m.QueueJump(0f);
        bool landed = false;
        for (int i = 0; i < 300 && !landed; i++)
        {
            landed = m.Step(1f, false, Down, Dt).Landed;
            Assert.IsFalse(stepWorld.Overlaps(m.Position, Half - tuning.skin));
        }

        Assert.IsTrue(landed);
        Assert.AreEqual(Vector2.up, m.Normal);
        Assert.Greater(m.Position.x, 4.9f, "段差の向こうへ出ているはず");
        Assert.IsTrue(predicted);
        Assert.AreEqual(Vector2.up, predictedNormal);
        Assert.AreEqual(m.Position.x, preview[preview.Count - 1].x, 0.05f);
    }

    [Test]
    public void 高い壁に突き当たったまま跳ぶと元の場所に降りる()
    {
        Steps(300, -1f, Down);
        Assert.AreEqual(0.9f, motor.Position.x, 0.03f);

        motor.QueueJump(0f);
        StepUntilLanded(-1f, Down);

        Assert.AreEqual(Vector2.up, motor.Normal);
        Assert.AreEqual(0.9f, motor.Position.x, 0.03f);
        Assert.AreEqual(FloorY, motor.Position.y, 0.03f);
    }

    [Test]
    public void 天井に頭を打つと上向きの速さが消える()
    {
        // 天井まで 2 マスしかない部屋。跳ぶと頭を打ち、決めた高さまで上がる前に落ち始める
        const string lowMap =
            "#####\n" +
            "#   #\n" +
            "#   #\n" +
            "#####";
        var lowWorld = new TileWorld(lowMap);
        var m = new SurfaceMotor(lowWorld, Half, tuning);
        m.Reset(new Vector2(2f, 1f));
        for (int i = 0; i < 30; i++) m.Step(0f, false, Down, Dt);
        Assert.IsTrue(m.Grounded);

        m.QueueJump(0f);
        int airSteps = 0;
        for (int i = 0; i < 300; i++)
        {
            airSteps++;
            if (m.Step(0f, false, Down, Dt).Landed) break;
        }

        int fullJumpSteps = Mathf.RoundToInt(2f * tuning.timeToApex / Dt);
        Assert.Less(airSteps, fullJumpSteps - 5, "頭を打ったら、すぐ落ち始めるはず");
    }

    [Test]
    public void 落下の速さは上限を超えない()
    {
        motor.Reset(new Vector2(3f, 11f));
        float maxSpeed = 0f;
        for (int i = 0; i < 200; i++)
        {
            if (Step(0f, Down).Landed) break;
            maxSpeed = Mathf.Max(maxSpeed, motor.Velocity.magnitude);
        }
        Assert.LessOrEqual(maxSpeed, tuning.maxFallSpeed + 0.01f);
        Assert.IsTrue(motor.Grounded);
    }

    [Test]
    public void 箱は斜め重力で床を滑って右の壁に寄る()
    {
        var box = new SlidingBody(world, 0.5f, tuning.skin);
        box.Reset(new Vector2(4f, 1f));

        for (int i = 0; i < 300; i++) box.Step(DownRight, Dt);

        // 段差（x=18）の左の面に当たって止まる。床には乗ったまま
        Assert.AreEqual(17f, box.Position.x, 0.03f);
        Assert.AreEqual(1f, box.Position.y, 0.03f);
        Assert.IsFalse(world.Overlaps(box.Position, 0.5f - tuning.skin));
    }

    [Test]
    public void 箱は通常重力では動かない()
    {
        var box = new SlidingBody(world, 0.5f, tuning.skin);
        box.Reset(new Vector2(4f, 1f));

        for (int i = 0; i < 100; i++) box.Step(Down, Dt);

        Assert.AreEqual(4f, box.Position.x, 0.001f);
        Assert.AreEqual(1f, box.Position.y, 0.03f);
    }

    [Test]
    public void 重力が変わって立てなくなると面を離れる()
    {
        Steps(50, 0f, Down);
        Assert.IsTrue(motor.Grounded);

        Vector2 right = Vector2.right * tuning.gravity;
        Step(0f, right);
        Assert.IsFalse(motor.Grounded);

        StepUntilLanded(0f, right);
        Assert.AreEqual(Vector2.left, motor.Normal);
        Assert.AreEqual(17.1f, motor.Position.x, 0.03f);
    }
    [Test]
    public void その場で跳んだ直後に右を入れると歩きながらの跳びと同じ所に降りる()
    {
        Steps(300, -1f, Down);
        float start = motor.Position.x;

        motor.QueueJump(0f);
        Step(0f, Down);
        Steps(3, 0f, Down);          // 0.08秒遅れて右を入れる
        StepUntilLanded(1f, Down);
        float late = motor.Position.x;

        Steps(300, -1f, Down);
        Assert.AreEqual(start, motor.Position.x, 0.03f);
        motor.QueueJump(0f);
        StepUntilLanded(1f, Down);   // 初めから右を入れて跳ぶ
        Assert.AreEqual(motor.Position.x, late, 0.05f);
        Assert.Greater(late, start + 5f);
    }

    [Test]
    public void 跳んでから時間がたつと左右を入れても動かない()
    {
        Steps(300, -1f, Down);
        float start = motor.Position.x;

        motor.QueueJump(0f);
        Step(0f, Down);
        Steps(10, 0f, Down);         // 0.2秒たってから右を入れる
        for (int i = 0; i < 200 && !motor.Grounded; i++) motor.Step(1f, false, Down, Dt);
        Assert.AreEqual(start, motor.Position.x, 0.2f);
    }

    [Test]
    public void 歩いて足場から落ちると歩き出しの位置によらず同じ所に着地する()
    {
        // 浮き足場（x=7..10, y=6）の上から右へ歩いて落ち、床に着地した x を比べる。
        // 歩き出しを 0.01 マスずつ、1コマぶん（約0.17マス）より広くずらす。ゆっくり歩きでも同じ
        foreach (bool slow in new[] { false, true })
        {
            float first = float.NaN;
            for (int k = 0; k <= 20; k++)
            {
                motor.Reset(new Vector2(8f + k * 0.01f, 7.2f));
                Steps(30, 0f, Down);
                Assert.IsTrue(motor.Grounded);
                Assert.AreEqual(6.9f, motor.Position.y, 0.03f);

                bool landed = false;
                for (int i = 0; i < 2000 && !landed; i++)
                {
                    landed = motor.Step(1f, slow, Down, Dt).Landed;
                }
                Assert.IsTrue(landed, "着地しなかった");
                Assert.AreEqual(FloorY, motor.Position.y, 0.03f);

                if (k == 0) first = motor.Position.x;
                else Assert.AreEqual(first, motor.Position.x, 0.001f, $"歩き出し {8f + k * 0.01f}、ゆっくり {slow}");
            }
        }
    }

    [Test]
    public void 重力があるときのQとEは歩きながら跳ぶのと同じ所へ着く()
    {
        foreach (int dir in new[] { -1, 1 })
        {
            // 歩きながら跳ぶ
            motor.Reset(new Vector2(12f, 1f));
            Steps(30, 0f, Down);
            motor.QueueJump(0f);
            StepUntilLanded(dir, Down);
            Vector2 walked = motor.Position;

            // 立ち止まって Q / E
            motor.Reset(new Vector2(12f, 1f));
            Steps(30, 0f, Down);
            motor.QueueJump(dir);
            StepUntilLanded(0f, Down);

            Assert.AreEqual(walked.x, motor.Position.x, 0.001f, $"向き {dir}");
            Assert.AreEqual(walked.y, motor.Position.y, 0.001f);
            Assert.Greater(Mathf.Abs(motor.Position.x - 12f), 5f, "横へ跳んでいない");
        }
    }

    // 宙に浮いた1マスの角へ、床から跳んで当てる
    private const string CornerMap =
        "###############\n" +
        "#             #\n" +
        "#             #\n" +
        "#             #\n" +
        "#      #      #\n" +
        "#             #\n" +
        "#             #\n" +
        "#             #\n" +
        "###############";

    /// <summary>1コマで、速さの向きと逆へ動いたか（横と縦のどちらか）</summary>
    private static bool MovedBack(Vector2 moved, Vector2 speed)
    {
        return (Mathf.Abs(moved.x) > 0.012f && moved.x * speed.x < -0.01f)
            || (Mathf.Abs(moved.y) > 0.012f && moved.y * speed.y < -0.01f);
    }

    [Test]
    public void 角に当たった跳びが行ったり来たりしない()
    {
        // 前は、縦の動きで横へよけた体を横の動きがよけ返し、角の前で最大30コマほど震えた（2026-12-24）
        var cornerWorld = new TileWorld(CornerMap);
        int nudged = 0;
        foreach (float move in new[] { -1f, 1f, -0.25f, 0.25f })
        {
            for (int k = 0; k <= 240; k++)
            {
                var m = new SurfaceMotor(cornerWorld, Half, tuning);
                m.Reset(new Vector2(1f + k * 0.05f, FloorY));
                for (int i = 0; i < 5; i++) m.Step(0f, false, Down, Dt);
                m.QueueJump(0f);

                int back = 0;
                for (int i = 0; i < 100; i++)
                {
                    Vector2 before = m.Position;
                    Vector2 speed = m.Velocity + Down * Dt;
                    SurfaceMotor.StepEvents e = m.Step(move, false, Down, Dt);
                    if (e.Nudge != Vector2.zero) nudged++;
                    if (e.Landed) break;
                    if (!e.Jumped && !m.Grounded && MovedBack(m.Position - before, speed)) back++;
                }
                Assert.LessOrEqual(back, 2, $"x={1f + k * 0.05f} 向き {move} で {back} 回戻った");
            }
        }
        Assert.Greater(nudged, 0, "角をよける場面が1つも無い。確かめになっていない");
    }

    [Test]
    public void 角の近くでも予告と実際の跳びがコマごとに一致する()
    {
        var cornerWorld = new TileWorld(CornerMap);
        var points = new List<Vector2>();
        foreach (Vector2 gravity in new[] { Down, DownRight, Vector2.zero })
        {
            foreach (float move in new[] { -1f, 0f, 1f })
            {
                for (int k = 0; k <= 120; k++)
                {
                    var m = new SurfaceMotor(cornerWorld, Half, tuning);
                    m.Reset(new Vector2(1f + k * 0.1f, FloorY));
                    for (int i = 0; i < 10; i++) m.Step(0f, false, gravity, Dt);
                    if (!m.Grounded) continue;

                    bool lands = m.PredictJump(move, false, 0f, gravity, Dt, 200, points, out Vector2 predictedNormal);
                    m.QueueJump(0f);
                    m.Step(move, false, gravity, Dt);
                    bool landed = false;
                    for (int i = 1; i < points.Count; i++)
                    {
                        landed = m.Step(move, false, gravity, Dt).Landed;
                        Assert.Less((m.Position - points[i]).magnitude, 0.001f, $"x={1f + k * 0.1f} 向き {move} {i}コマめ");
                    }
                    Assert.AreEqual(lands, landed);
                    if (lands) Assert.AreEqual(predictedNormal, m.Normal);
                }
            }
        }
    }
}
