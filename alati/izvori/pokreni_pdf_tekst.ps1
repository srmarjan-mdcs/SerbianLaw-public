# Pokreće izvlačenje teksta iz PDF-ova (pdf_tekst.py --prati) u pozadini kao
# Windows zakazani zadatak "SerbianLaw-pdf-tekst", paralelno sa preuzimanjem.
# Ne koristi mrežu. Prati preuzimanje i završava kad su svi PDF-ovi obrađeni.
#
#   .\alati\izvori\pokreni_pdf_tekst.ps1             # pokreni
#   .\alati\izvori\pokreni_pdf_tekst.ps1 -Zaustavi   # zaustavi (nastavak istom komandom)
#   .\alati\izvori\pokreni_pdf_tekst.ps1 -Ukloni     # obriši zadatak
param([int]$Radnika = 6, [string]$Kes = "", [switch]$Zaustavi, [switch]$Ukloni)
$ErrorActionPreference = "Stop"
$Ime = "SerbianLaw-pdf-tekst"
$Repo = (Resolve-Path "$PSScriptRoot\..\..").Path
if (-not $Kes) { $Kes = Join-Path (Split-Path $Repo -Parent) "SerbianLaw-kes" }
if ($Zaustavi -or $Ukloni) {
    Stop-ScheduledTask -TaskName $Ime -ErrorAction SilentlyContinue
    if ($Ukloni) { Unregister-ScheduledTask -TaskName $Ime -Confirm:$false }
    return
}
$Pythonw = (Get-Command pythonw.exe -ErrorAction SilentlyContinue).Source
if (-not $Pythonw) { $Pythonw = Join-Path $env:LOCALAPPDATA "Programs\Python\Python313\pythonw.exe" }
if (-not (Test-Path $Pythonw)) { throw "Nije pronađen pythonw.exe (ni u PATH-u ni u $Pythonw)." }
$Dnevnik = Join-Path $Kes "pis\dnevnik-pdf-tekst.txt"
$Argumenti = "`"$Repo\alati\izvori\pdf_tekst.py`" --prati --radnika $Radnika --kes `"$Kes`" --log `"$Dnevnik`""
$Akcija = New-ScheduledTaskAction -Execute $Pythonw -Argument $Argumenti -WorkingDirectory $Repo
$Podesavanja = New-ScheduledTaskSettingsSet -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
    -ExecutionTimeLimit ([TimeSpan]::Zero) -MultipleInstances IgnoreNew -StartWhenAvailable
$Korisnik = New-ScheduledTaskPrincipal -UserId "$env:USERDOMAIN\$env:USERNAME" -LogonType Interactive -RunLevel Limited
# pokretanje i posle restarta (npr. Windows Update): posao nastavlja iz keša
$Okidac = New-ScheduledTaskTrigger -AtLogOn -User "$env:USERDOMAIN\$env:USERNAME"
Register-ScheduledTask -TaskName $Ime -Action $Akcija -Trigger $Okidac -Settings $Podesavanja -Principal $Korisnik -Force | Out-Null
Start-ScheduledTask -TaskName $Ime
Write-Output "Pokrenuto: $Ime. Dnevnik: $Dnevnik"
