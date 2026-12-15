<#
  Nainštaluje automatické spustenie Fader Start po prihlásení do Windows
  (Plánovač úloh, úloha „FaderStart“, oneskorenie ~10 s).

  Spustenie:  install.bat   (alebo)   powershell -ExecutionPolicy Bypass -File .\install.ps1
  Vyžaduje práva správcu – skript si ich sám vypýta (okno UAC).
#>
param(
    [string]$ExePath = (Join-Path $PSScriptRoot 'FaderStart.exe'),
    [int]$DelaySeconds = 10,
    [string]$UserName = "$env:USERDOMAIN\$env:USERNAME"
)

$ErrorActionPreference = 'Stop'
$TaskName = 'FaderStart'

function Pause-End {
    if ($Host.Name -eq 'ConsoleHost') { Write-Host ''; Read-Host 'Stlač Enter pre zatvorenie' | Out-Null }
}

try {
    if (-not (Test-Path -LiteralPath $ExePath)) {
        throw "Nenašiel som $ExePath. Skopíruj FaderStart.exe do toho istého priečinka ako install.ps1."
    }
    $ExePath = (Resolve-Path -LiteralPath $ExePath).Path

    $isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()
        ).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
    if (-not $isAdmin) {
        Write-Host 'Potrebujem práva správcu, otvorí sa okno UAC...'
        $argList = @('-NoProfile', '-ExecutionPolicy', 'Bypass', '-File', "`"$PSCommandPath`"",
            '-ExePath', "`"$ExePath`"", '-DelaySeconds', $DelaySeconds, '-UserName', "`"$UserName`"")
        Start-Process -FilePath 'powershell.exe' -ArgumentList $argList -Verb RunAs
        return
    }

    $action = New-ScheduledTaskAction -Execute $ExePath -WorkingDirectory (Split-Path -Parent $ExePath)
    $trigger = New-ScheduledTaskTrigger -AtLogOn -User $UserName
    $trigger.Delay = "PT${DelaySeconds}S"
    $settings = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
        -StartWhenAvailable -MultipleInstances IgnoreNew -ExecutionTimeLimit ([TimeSpan]::Zero) `
        -RestartCount 3 -RestartInterval (New-TimeSpan -Minutes 1)
    $principal = New-ScheduledTaskPrincipal -UserId $UserName -LogonType Interactive -RunLevel Limited

    Register-ScheduledTask -TaskName $TaskName -Action $action -Trigger $trigger `
        -Settings $settings -Principal $principal `
        -Description 'Fader start: Sonifex S2 -> Numato -> MIDI -> Traktor (Radio 9)' -Force | Out-Null

    Write-Host "Hotovo. Úloha '$TaskName' sa spustí $DelaySeconds s po prihlásení používateľa $UserName." -ForegroundColor Green
    Write-Host "Program: $ExePath"
    $answer = Read-Host 'Spustiť Fader Start hneď teraz? (a/n)'
    if ($answer -match '^[aAyY]') {
        Start-ScheduledTask -TaskName $TaskName
        Write-Host 'Spustené – hľadaj ikonu pri hodinách.'
    }
}
catch {
    Write-Host "CHYBA: $($_.Exception.Message)" -ForegroundColor Red
}
Pause-End
