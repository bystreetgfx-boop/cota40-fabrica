# Programa el analista para que Windows lo lance solo todos los días a las 09:00.
# Si el PC está apagado a esa hora, se ejecuta en cuanto lo enciendas.
# Para quitarlo:  Unregister-ScheduledTask -TaskName "Analista del bunker" -Confirm:$false
$python = (Get-Command python).Source -replace 'python\.exe$', 'pythonw.exe'   # pythonw: sin ventana negra
$accion = New-ScheduledTaskAction -Execute $python -Argument ('"' + (Join-Path $PSScriptRoot "analista\analista.py") + '"') -WorkingDirectory (Join-Path $PSScriptRoot "analista")
$cuando = New-ScheduledTaskTrigger -Daily -At 9:00
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
Register-ScheduledTask -TaskName "Analista del bunker" -Action $accion -Trigger $cuando -Settings $ajustes `
    -Description "Lee métricas y comentarios de YouTube, Instagram y TikTok y deja el informe en informes\ULTIMO.html" -Force | Out-Null
Write-Output "Tarea programada: todos los días a las 09:00 (python: $python)"
