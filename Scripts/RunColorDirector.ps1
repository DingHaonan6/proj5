$editor='E:\UE_5.9\Engine\Binaries\Win64\UnrealEditor-Cmd.exe'
$args=@('E:\gpt_workspace\proj3\MutualNoYield.uproject','-unattended','-nop4','-nosplash','-NoSound','-nullrhi','-Multiprocess','-ini:Engine:[Zen]:AutoLaunch=false','-DDC=InstalledNoZenLocalFallback','-DDC-ForceMemoryCache','-ExecutePythonScript=E:\gpt_workspace\proj3\Scripts\InstallDuoColorDirector.py','-ExecCmds=quit','-abslog=E:\gpt_workspace\proj3\Saved\Logs\InstallDuoColorDirector2.log')
$p=Start-Process -FilePath $editor -ArgumentList $args -WorkingDirectory 'E:\gpt_workspace\proj3' -WindowStyle Hidden -PassThru
$p.WaitForExit()
Write-Output "EXIT=$($p.ExitCode)"
Get-Content 'E:\gpt_workspace\proj3\Saved\Logs\InstallDuoColorDirector2.log' | Select-String 'COLOR_DIRECTOR|LogBlueprint: Error|LogEditorPythonExecuter' | Select-Object -Last 80
