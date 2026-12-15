<#
  Zruší automatické spustenie Fader Start (zmaže úlohu „FaderStart“ z Plánovača úloh).
  Spustenie:  uninstall.bat   (alebo)   powershell -ExecutionPolicy Bypass -File .\uninstall.ps1
#>
$ErrorActionPreference = 'Stop'
$TaskName = 'FaderStart'

function Pause-End {
    if ($Host.Name -eq 'ConsoleHost') { Write-Host ''; Read-Host 'Stlač Enter pre zatvorenie' | Out-Null }
}

try {
    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
        ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $isAdmin) {
        Write-Host 'Potrebujem práva správcu, otvorí sa okno UAC...'
        Start-Process -FilePath 'powershell.exe' -Verb RunAs -ArgumentList @(
            '-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"")
        return
    }
    if (Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue) {
        Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
        Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
        Write-Host "Úloha '$TaskName' bola zmazaná. Fader Start sa už sám nespustí." -ForegroundColor Green
    }
    else {
        Write-Host "Úloha '$TaskName' neexistuje, nie je čo mazať."
    }
}
catch {
    Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red
}
Pause-End
