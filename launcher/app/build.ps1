# Builds the owner's launcher, the packer and the checks with the compiler every Windows has. No download, no Visual Studio.
#   build.ps1 -Mine <the owner's launcher folder>            into its folder Saved
param([Parameter(Mandatory)][string]$Mine,[string]$Out)
$ErrorActionPreference='Stop'
Add-Type -AssemblyName PresentationFramework,PresentationCore,WindowsBase
$Mine=(Resolve-Path $Mine).Path; if(!$Out){$Out=Join-Path $Mine 'Saved'}
$Out=(New-Item -ItemType Directory -Force $Out).FullName
$net="$env:SystemRoot\Microsoft.NET\Framework64\v4.0.30319"; $s=$PSScriptRoot; $tests=Join-Path (Split-Path $s) 'tests'
$brand=[IO.File]::ReadAllText("$Mine\brand.json") | ConvertFrom-Json
$version=[IO.File]::ReadAllText("$s\version.txt").Trim()

if(Test-Path "$Mine\icon.ico"){Copy-Item "$Mine\icon.ico" "$Out\launcher.ico" -Force}
else{. "$s\Icons.ps1"; Save-Icon $brand.accent $(if(Test-Path "$Mine\icon.png"){"$Mine\icon.png"}) "$Out\launcher.ico"}
$quoted={param($text) '"'+([string]$text).Replace('\','\\').Replace('"','\"')+'"'}
[IO.File]::WriteAllText("$Out\Named.cs","[assembly: System.Reflection.AssemblyTitle($(& $quoted $brand.name))]`n[assembly: System.Reflection.AssemblyProduct($(& $quoted $brand.name))]`n[assembly: System.Reflection.AssemblyVersion(`"$version.0`")]`n")

$parts='Brand','Pieces','Library','Install','Saves','Played','People','Access','GameAccess','Invite','Session','Server' | ForEach-Object {"$s\$_.cs"}
$shell='Launcher','Looks','Pages','Manage','LibraryPage' | ForEach-Object {"$s\$_.cs"}
$window="/r:System.Xaml.dll","/r:System.Windows.Forms.dll","/r:$net\WPF\PresentationCore.dll","/r:$net\WPF\PresentationFramework.dll","/r:$net\WPF\WindowsBase.dll","/r:$net\WPF\UIAutomationTypes.dll",
    "/resource:$s\Window.xaml,window","/resource:$s\empty.json,index","/resource:$Out\launcher.ico,icon"
$all='/nologo','/platform:x64','/optimize+','/codepage:65001','/nowarn:649','/r:System.Security.dll','/r:System.Net.Http.dll','/r:System.Web.Extensions.dll','/r:Microsoft.VisualBasic.dll',"/resource:$Mine\brand.json,brand"
# All four side by side, it saves half of the time
$jobs=[ordered]@{
    'Packer.exe'=@("$s\Brand.cs","$s\Pieces.cs","$s\Packer.cs")
    'Checks.exe'=$parts+"$tests\Checks.cs"
    'Launcher.exe'=@('/target:winexe',"/win32icon:$Out\launcher.ico","/win32manifest:$s\launcher.manifest","$Out\Named.cs")+$window+$parts+$shell
    'Look.exe'=@('/main:Look')+$window+$parts+$shell+"$tests\Look.cs"
}
$runs=foreach($name in $jobs.Keys){
    $words=@($all+"/out:$Out\$name"+$jobs[$name] | ForEach-Object {"`"$_`""}) -join ' '
    $how=New-Object Diagnostics.ProcessStartInfo "$net\csc.exe",$words; $how.UseShellExecute=$false; $how.RedirectStandardOutput=$true; $how.CreateNoWindow=$true
    $run=[Diagnostics.Process]::Start($how); @{name=$name; run=$run; said=$run.StandardOutput.ReadToEndAsync()}
}
$bad=foreach($one in $runs){$one.run.WaitForExit(); if($one.said.Result.Trim()){$one.said.Result.Trim() | Out-Host}; if($one.run.ExitCode){$one.name}}
if($bad){throw "$($bad -join ' and ') did not build"}
Get-Item "$Out\Launcher.exe" | ForEach-Object {"$($brand.name) $version  $([math]::Round($_.Length/1kb)) KB"}
