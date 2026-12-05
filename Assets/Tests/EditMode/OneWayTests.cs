using NUnit.Framework;
using UnityEngine;

/// <summary>
/// 一方通行の足場（T U [ ]）。立てる面は世界で決まっていて、重力を回しても変わらない
/// </summary>
public class OneWayTests
{
    // 床は y=0、天井は y=9。上向きの足場 T は x=3..5, y=3。下向きの足場 U は x=7, y=6
    private const string Map =
        "##########\n" +
        "#        #\n" +
        "#        #\n" +
        "#      U #\n" +
        "#        #\n" +
        "#        #\n" +
        "#  TTT   #\n" +
        "#        #\n" +
        "#        #\n" +
        "##########";

    // 左向きの足場 [ は x=5, y=3。壁は x=0 と x=9
    private const string SideMap =
        "##########\n" +
        "#        #\n" +
        "#        #\n" +
        "#    [   #\n" +
        "#        #\n" +
        "#        #\n" +
        "##########";

    private const float Dt = 0.02f;
    private const float Half = 0.4f;

    private GameTuning tuning;

    private Vector2 Down => Vector2.down * tuning.gravity;
    private Vector2 Up => Vector2.up * tuning.gravity;

    [SetUp]
    public void SetUp()
    {
        tuning = ScriptableObject.CreateInstance<GameTuning>();
    }

    [TearDown]
    public void TearDown()
    {
        Object.DestroyImmediate(tuning);
    }

    private SurfaceMotor Motor(string map, Vector2 start)
    {
        var motor = new SurfaceMotor(new TileWorld(map), Half, tuning);
        motor.Reset(start);
        return motor;
    }

    private static void StepUntilLanded(SurfaceMotor motor, float move, Vector2 gravity, int maxSteps = 500)
    {
        for (int i = 0; i < maxSteps; i++)
        {
            if (motor.Step(move, false, gravity, Dt).Landed) return;
        }
        Assert.Fail("着地しなかった");
    }

    [Test]
    public void 上向きの足場に上から落ちると立てる()
    {
        SurfaceMotor motor = Motor(Map, new Vector2(4f, 6f));
        StepUntilLanded(motor, 0f, Down);

        Assert.AreEqual(Vector2.up, motor.Normal);
        Assert.AreEqual(3.9f, motor.Position.y, 0.03f);
    }

    [Test]
    public void 下から跳ぶと上向きの足場を抜けて上に立つ()
    {
        SurfaceMotor motor = Motor(Map, new Vector2(4f, 1f));
        StepUntilLanded(motor, 0f, Down);
        Assert.AreEqual(0.9f, motor.Position.y, 0.03f);

        motor.QueueJump(0f);
        motor.Step(0f, false, Down, Dt);
        StepUntilLanded(motor, 0f, Down);

        Assert.AreEqual(Vector2.up, motor.Normal);
        Assert.AreEqual(3.9f, motor.Position.y, 0.03f);
    }

    [Test]
    public void 横からは歩いて抜ける()
    {
        // 足場と同じ高さの床の上を作り、足場のマスを横切る
        const string map =
            "#######\n" +
            "#     #\n" +
            "#  T  #\n" +
            "#######";
        SurfaceMotor motor = Motor(map, new Vector2(1f, 1f));
        StepUntilLanded(motor, 0f, Down);
        for (int i = 0; i < 200; i++) motor.Step(1f, false, Down, Dt);

        Assert.IsTrue(motor.Grounded);
        Assert.AreEqual(Vector2.up, motor.Normal);
        Assert.AreEqual(5.1f, motor.Position.x, 0.03f);
        Assert.AreEqual(0.9f, motor.Position.y, 0.03f);
    }

    [Test]
    public void 重力を上へ回すと上向きの足場を裏から抜ける()
    {
        SurfaceMotor motor = Motor(Map, new Vector2(4f, 6f));
        StepUntilLanded(motor, 0f, Down);
        Assert.AreEqual(3.9f, motor.Position.y, 0.03f);

        StepUntilLanded(motor, 0f, Up);

        Assert.AreEqual(Vector2.down, motor.Normal);
        Assert.AreEqual(8.1f, motor.Position.y, 0.03f);   // 天井まで抜けた
    }

    [Test]
    public void 下向きの足場は上の重力で裏に立てる()
    {
        SurfaceMotor motor = Motor(Map, new Vector2(7f, 1f));
        StepUntilLanded(motor, 0f, Up);

        Assert.AreEqual(Vector2.down, motor.Normal);
        Assert.AreEqual(5.1f, motor.Position.y, 0.03f);

        // 下の重力に戻すと、下向きの足場は上から抜けて床へ落ちる
        motor.Reset(new Vector2(7f, 7.5f));
        StepUntilLanded(motor, 0f, Down);
        Assert.AreEqual(0.9f, motor.Position.y, 0.03f);
    }

    [Test]
    public void 左向きの足場は左からだけ止める()
    {
        Vector2 right = Vector2.right * tuning.gravity;
        Vector2 left = Vector2.left * tuning.gravity;

        SurfaceMotor motor = Motor(SideMap, new Vector2(2f, 3f));
        StepUntilLanded(motor, 0f, right);
        Assert.AreEqual(Vector2.left, motor.Normal);
        Assert.AreEqual(4.1f, motor.Position.x, 0.03f);

        motor = Motor(SideMap, new Vector2(7f, 3f));
        StepUntilLanded(motor, 0f, left);
        Assert.AreEqual(Vector2.right, motor.Normal);
        Assert.AreEqual(0.9f, motor.Position.x, 0.03f);   // 左の壁まで抜けた
    }

    [Test]
    public void 箱も同じ決まりで止まり抜ける()
    {
        var body = new SlidingBody(new TileWorld(Map), 0.5f, tuning.skin, tuning.maxFallSpeed);
        body.Reset(new Vector2(4f, 6f));
        for (int i = 0; i < 200; i++) body.Step(Down, Dt);
        Assert.AreEqual(4f, body.Position.y, 0.03f);

        for (int i = 0; i < 200; i++) body.Step(Up, Dt);
        Assert.AreEqual(8f, body.Position.y, 0.03f);
    }
}
