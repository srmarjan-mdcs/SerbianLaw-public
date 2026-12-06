# Pokreće preuzimanje sa PIS-a u pozadini, nezavisno od terminala i sesije.
#
# Registruje Windows zakazani zadatak "SerbianLaw-preuzimanje" (samo za
# trenutnog korisnika, bez administratorskih prava) i odmah ga pokreće.
# Zadatak radi i na bateriji, nema vremensko ograničenje i ne pokreće drugu
# kopiju dok prva radi. Sama skripta sprečava spavanje računara dok radi
# (SetThreadExecutionState); zatvaranje poklopca ga i dalje uspavljuje.
# Prekid je bezbedan: ponovno pokretanje nastavlja iz keša.
#
#   .\alati\izvori\pokreni_u_pozadini.ps1                 # popis + zakoni
#   .\alati\izvori\pokreni_u_pozadini.ps1 -Komanda popis   # samo popis
#   .\alati\izvori\pokreni_u_pozadini.ps1 -Zaustavi        # zaustavi
#   .\alati\izvori\pokreni_u_pozadini.ps1 -Ukloni          # obriši zadatak
#
# Napredak: Get-Content <keš>\pis\dnevnik.txt -Tail 20 -Wait
param(
    [string]$Komanda = "sve",
    [string]$Vrste = "ustav,zakon,zakonik",
    [string]$Kes = "",
    [switch]$Zaustavi,
    [switch]$Ukloni
)
$ErrorActionPreference = "Stop"
$Ime = "SerbianLaw-preuzimanje"
$Repo = (Resolve-Path "$PSScriptRoot\..\..").Path
if (-not $Kes) { $Kes = Join-Path (Split-Path $Repo -Parent) "SerbianLaw-kes" }

if ($Zaustavi -or $Ukloni) {
    Stop-ScheduledTask -TaskName $Ime -ErrorAction SilentlyContinue
    if ($Ukloni) { Unregister-ScheduledTask -TaskName $Ime -Confirm:$false }
    return
}

$Pythonw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $Pythonw) { $Pythonw = Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\pythonw.exe" }
if (-not (Test-Path $Pythonw)) { throw "Nije pronađen pythonw.exe (Python 3.11+)." }

$Dnevnik = Join-Path $Kes "pis\dnevnik.txt"
$Argumenti = "`"$Repo\alati\izvori\pis.py`" $Komanda --vrste `"$Vrste`" --kes `"$Kes`" --log `"$Dnevnik`""

$Akcija = New-ScheduledTaskAction -Execute $Pythonw -Argument $Argumenti -WorkingDirectory $Repo
$Podesavanja = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable
$Korisnik = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
# pokretanje i posle restarta (npr. Windows Update): posao nastavlja iz keša
$Okidac = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
Register-ScheduledTask -TaskName $Ime -Action $Akcija -Trigger $Okidac -Settings $Podesavanja -Principal $Korisnik -Force | Out-Null
Start-ScheduledTask -TaskName $Ime
Write-Output "Pokrenuto: $Ime ($Komanda). Dnevnik: $Dnevnik"
