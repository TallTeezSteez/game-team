# Tries to break the launcher, six parts side by side. About half a minute. check.ps1 <folder that doesn't exist yet> <the owner's folder Saved>
param([Parameter(Mandatory)][string]$Folder,[Parameter(Mandatory)][string]$Built)
$env:TOGETHER=(Resolve-Path (Join-Path (Split-Path $PSScriptRoot) 'TOGETHER.md')).Path
$ErrorActionPreference='Stop' # a part that never started is no pass
$checks=(Resolve-Path (Join-Path $Built 'Checks.exe')).Path
New-Item -ItemType Directory $Folder -ErrorAction Stop | Out-Null
$port=8790
$parts='updates','stops','wrong','mends','rest','friends'
$runs=foreach($part in $parts){
    ++$port
    $run=Start-Process $checks "`"$Folder\$part`" $port $part" -NoNewWindow -PassThru -RedirectStandardOutput "$Folder\$part.txt" -RedirectStandardError "$Folder\$part-trouble.txt"
    $null=$run.Handle; $run
}
$runs | Wait-Process
Get-ChildItem $Folder -Filter *.txt | ForEach-Object {if($_.Length){$_.BaseName; Get-Content $_.FullName}}
$passed=@($parts | Where-Object {(Get-Content "$Folder\$_.txt" -Raw) -match 'All \d+ passed'}).Count
if(($runs | Where-Object ExitCode) -or $passed -ne $parts.Count){'FAILED'; exit 1}
'All six parts passed'
