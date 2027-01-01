# Erstellt den dauerhaften Signaturschluessel fuer die Android-App. Nur auf dem eigenen PC ausfuehren.
# Er liegt danach AUSSERHALB des Projekts. Geht er verloren, kann keine App-Version mehr die alte ersetzen.
param([string]$Ordner = (Join-Path $env:USERPROFILE 'Alexandria-Schluessel'))
$ErrorActionPreference = 'Stop'
$projekt = (Resolve-Path (Join-Path $PSScriptRoot '..')).Path.TrimEnd('\') + '\'
$ziel = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Ordner)
if (($ziel.TrimEnd('\') + '\').StartsWith($projekt, [StringComparison]::OrdinalIgnoreCase)) { throw 'Der Schluessel darf nicht im Projektordner liegen.' }
$p12 = Join-Path $ziel 'alexandria.p12'
if (Test-Path $p12) { throw "Es gibt schon einen Schluessel: $p12. Er wird nicht ueberschrieben." }
New-Item -ItemType Directory -Force $ziel | Out-Null
$a = Read-Host 'Neues Passwort (mindestens 14 Zeichen, im Passwortmanager ablegen)' -AsSecureString
$b = Read-Host 'Noch einmal' -AsSecureString
$klar = { param($s) [Net.NetworkCredential]::new('', $s).Password }
if ((& $klar $a) -cne (& $klar $b)) { throw 'Die Passwoerter sind verschieden.' }
if ((& $klar $a).Length -lt 14) { throw 'Das Passwort ist zu kurz.' }
if ((& $klar $a) -notmatch '^[\x21-\x7E]+$') { throw 'Bitte nur Buchstaben ohne Umlaute, Ziffern und uebliche Zeichen, keine Leerzeichen.' }
# Neutraler Name: Er steht spaeter lesbar in jeder App-Datei
$z = New-SelfSignedCertificate -Type Custom -Subject 'CN=Alexandria' -FriendlyName 'alexandria' -KeyAlgorithm RSA -KeyLength 4096 -HashAlgorithm SHA256 -KeyExportPolicy Exportable -KeyUsage DigitalSignature -NotAfter (Get-Date).AddYears(40) -CertStoreLocation 'Cert:\CurrentUser\My'
try { Export-PfxCertificate -Cert $z -FilePath $p12 -Password $a | Out-Null } finally { Remove-Item "Cert:\CurrentUser\My\$($z.Thumbprint)" -DeleteKey }
$sha = [Security.Cryptography.SHA256]::Create()
$finger = (($sha.ComputeHash($z.RawData) | ForEach-Object { $_.ToString('x2') }) -join '')
Set-Content (Join-Path $ziel 'fingerabdruck.txt') $finger -Encoding ascii
Write-Host "`nFertig: $p12`nFingerabdruck (nicht geheim): $finger"
Write-Host 'Jetzt: 1. Datei auf einen USB-Stick kopieren. 2. Passwort im Passwortmanager speichern.'
Write-Host 'Zum Hinterlegen bei GitHub (Text in die Zwischenablage, danach dort einfuegen):'
Write-Host "  [Convert]::ToBase64String([IO.File]::ReadAllBytes('$p12')) | Set-Clipboard"
