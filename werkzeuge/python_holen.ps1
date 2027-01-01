# Laedt das offizielle eingebettete Python und prueft die Signatur, bevor es benutzt wird.
$ErrorActionPreference = "Stop"
$ProgressPreference = "SilentlyContinue"
$version = "3.13.5"
$wurzel = Split-Path $PSScriptRoot -Parent
$ziel = Join-Path $wurzel "laufzeit"
$neu = Join-Path $wurzel "laufzeit.neu"
$zip = Join-Path $env:TEMP "alexandria-python.zip"
try {
  [Net.ServicePointManager]::SecurityProtocol = [Net.SecurityProtocolType]::Tls12
  Write-Host "  Lade Python $version von python.org ..."
  Invoke-WebRequest "https://www.python.org/ftp/python/$version/python-$version-embed-amd64.zip" -OutFile $zip -UseBasicParsing
  if (Test-Path $neu) { Remove-Item $neu -Recurse -Force }
  Expand-Archive $zip $neu
  $s = Get-AuthenticodeSignature (Join-Path $neu "python.exe")
  if ($s.Status -ne "Valid" -or $s.SignerCertificate.Subject -notmatch "Python Software Foundation") { throw "Die Signatur von python.exe ist ungueltig." }
  if (Test-Path $ziel) { Remove-Item $ziel -Recurse -Force }
  Move-Item $neu $ziel
  Remove-Item $zip
  Write-Host "  Fertig."
} catch {
  Write-Host "  Das hat nicht geklappt: $_"
  Write-Host "  Alternative: Python von https://www.python.org installieren und neu starten."
  exit 1
}
