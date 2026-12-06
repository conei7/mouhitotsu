// Library/stage_check/stage_id.txt に書いたIDの面へ移る（例: w3_3_3）。TitleScene から再生している間に実行する
string id = System.IO.File.ReadAllText(System.IO.Path.Combine(UnityEngine.Application.dataPath, "../Library/stage_check/stage_id.txt")).Trim();
StageManager.GoToStage(id);
return "go " + id;
