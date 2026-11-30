// follow.cs と replay.cs が書いた記録を読む
string scene = UnityEngine.SceneManagement.SceneManager.GetActiveScene().name;
return UnityEditor.SessionState.GetString("mhauto", "(none)") + " | scene=" + scene + " stage=" + (StageManager.CurrentStageData != null ? StageManager.CurrentStageData.name : "-");
