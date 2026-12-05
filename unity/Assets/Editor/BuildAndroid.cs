#if UNITY_EDITOR
using System.IO;
using UnityEditor;
using UnityEditor.Build;
using UnityEditor.SceneManagement;
using UnityEngine;

namespace BedrockSeed2D.Editor
{
    public static class BuildAndroid
    {
        private const string ScenePath = "Assets/Scenes/Main.unity";

        [MenuItem("BedrockSeed2D/Build Android APK")]
        public static void Build()
        {
            var projectRoot = Directory.GetParent(Application.dataPath).FullName;
            Directory.CreateDirectory(Path.Combine(Application.dataPath, "Scenes"));
            var scene = EditorSceneManager.NewScene(
                NewSceneSetup.EmptyScene, NewSceneMode.Single);
            EditorSceneManager.SaveScene(scene, ScenePath);
            EditorBuildSettings.scenes = new[]
            {
                new EditorBuildSettingsScene(ScenePath, true)
            };

            if (!EditorUserBuildSettings.SwitchActiveBuildTarget(
                    BuildTargetGroup.Android, BuildTarget.Android))
                throw new BuildFailedException("Could not switch to the Android build target.");
            PlayerSettings.productName = "BedrockSeed2D";
            PlayerSettings.SetApplicationIdentifier(
                BuildTargetGroup.Android, "org.bedrockseed2d.app");
            PlayerSettings.Android.minSdkVersion =
                AndroidSdkVersions.AndroidApiLevel23;
            PlayerSettings.Android.targetArchitectures = AndroidArchitecture.ARM64;
            PlayerSettings.SetScriptingBackend(
                BuildTargetGroup.Android, ScriptingImplementation.Mono2x);
            PlayerSettings.stripEngineCode = true;

            var configuredOutput =
                System.Environment.GetEnvironmentVariable("BEDROCKSEED2D_APK_PATH")
                ?? "Build/BedrockSeed2D.apk";
            var output = Path.GetFullPath(Path.IsPathRooted(configuredOutput)
                ? configuredOutput
                : Path.Combine(projectRoot, configuredOutput));
            Directory.CreateDirectory(Path.GetDirectoryName(output));
            var report = BuildPipeline.BuildPlayer(new BuildPlayerOptions
            {
                scenes = new[] { ScenePath },
                locationPathName = output,
                target = BuildTarget.Android,
                options = BuildOptions.None
            });
            if (report.summary.result != UnityEditor.Build.Reporting.BuildResult.Succeeded)
                throw new BuildFailedException(
                    $"Android APK build failed: {report.summary.result}");
            Debug.Log($"Created Android APK: {output}");
        }

    }
}
#endif
