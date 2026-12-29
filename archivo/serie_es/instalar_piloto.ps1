# Programa el PILOTO DIARIO de COTA -40: cada día a las 12:00 prepara y monta el episodio y lo publica a la mejor hora aprendida.
# Si el PC está apagado a esa hora, arranca en cuanto lo enciendas. No hace nada mientras config.json -> publicar -> activo sea false.
# Para quitarlo:  Unregister-ScheduledTask -TaskName "Piloto COTA -40" -Confirm:$false
$python = (Get-Command python).Source -replace 'python\.exe$', 'pythonw.exe'
$accion = New-ScheduledTaskAction -Execute $python -Argument ('"' + (Join-Path $PSScriptRoot "motor\piloto.py") + '"') -WorkingDirectory (Join-Path $PSScriptRoot "motor")
$cuando = New-ScheduledTaskTrigger -Daily -At 12:00
$ajustes = New-ScheduledTaskSettingsSet -StartWhenAvailable -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -WakeToRun -ExecutionTimeLimit (New-TimeSpan -Hours 11)
Register-ScheduledTask -TaskName "Piloto COTA -40" -Action $accion -Trigger $cuando -Settings $ajustes `
    -Description "Un episodio al día: votos -> rama -> montaje -> publicación. Log en logs\piloto.log" -Force | Out-Null
Write-Output "Piloto programado: todos los días a las 12:00"
