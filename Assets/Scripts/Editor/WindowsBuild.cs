using System.Linq;
using UnityEditor;
using UnityEditor.Build.Reporting;
using UnityEngine;

/// <summary>
/// Windows版を Builds/Windows へ書き出す。Editor の画面を開かずに作れる。
/// 使い方（プロジェクトのフォルダで。Editor は閉じておく）:
///   Unity.exe -batchmode -quit -projectPath . -buildTarget Win64 -executeMethod WindowsBuild.Run -logFile Logs/build_win.log
/// </summary>
public static class WindowsBuild
{
    public static void Run()
    {
        var options = new BuildPlayerOptions
        {
            scenes = EditorBuildSettings.scenes.Where(s => s.enabled).Select(s => s.path).ToArray(),
            locationPathName = "Builds/Windows/mouhitotsu.exe",
            target = BuildTarget.StandaloneWindows64,
        };
        BuildSummary summary = BuildPipeline.BuildPlayer(options).summary;
        Debug.Log("WindowsBuild " + summary.result + " " + summary.totalTime);
        if (Application.isBatchMode) EditorApplication.Exit(summary.result == BuildResult.Succeeded ? 0 : 1);
    }
}
