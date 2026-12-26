using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

/// <summary>
/// ブラウザ版を Builds/WebGL へ書き出す。Editor の画面を開かずに作れる。
/// 使い方（プロジェクトのフォルダで。Editor は閉じておく）:
///   Unity.exe -batchmode -quit -projectPath . -buildTarget WebGL -executeMethod WebBuild.Run -logFile Logs/build.log
/// </summary>
public static class WebBuild
{
    public static void Run()
    {
        var options = new BuildPlayerOptions
        {
            scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
            locationPathName = "Builds/WebGL",
            target = BuildTarget.WebGL,
        };
        BuildSummary summary = BuildPipeline.BuildPlayer(options).summary;
        Debug.Log("WebBuild " + summary.result + " " + summary.totalTime);
        if (Application.isBatchMode) EditorApplication.Exit(summary.result == BuildResult.Succeeded ? 0 : 1);
    }
}
