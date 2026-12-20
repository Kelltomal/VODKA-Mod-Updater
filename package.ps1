$ErrorActionPreference='Stop'
Set-Location $PSScriptRoot
$cc="$env:WINDIR\Microsoft.NET\Framework64\v4.0.30319\csc.exe"
$flags=@('/nologo','/target:winexe','/platform:x64','/optimize+','/resource:miami.png,miami.png')
$items=@('VODKA-Mod-Updater.exe','ShortcutTool.exe','Scan.cmd','ChooseFolder.cmd','AutoUpdate.cmd','CreateShortcut.cmd','README.md')
if(!(Test-Path dist/VODKA-Mod-Updater.exe)){throw 'Run build.cmd first'}
Copy-Item CreateShortcut.cmd,Scan.cmd,ChooseFolder.cmd,AutoUpdate.cmd,README.md dist -Force
& $cc @flags /define:HELPER /out:dist/ShortcutTool.exe Setup.cs
if($LASTEXITCODE){throw 'Shortcut helper build failed'}
$resources=$items | ForEach-Object {"/resource:dist\$_,$_"}
& $cc @flags @resources /define:TEST /out:TestSetup.exe Setup.cs
if($LASTEXITCODE){throw 'Test build failed'}
$p=Start-Process -WindowStyle Hidden -FilePath "$pwd\TestSetup.exe" -Wait -PassThru
if($p.ExitCode){throw 'Setup test failed. See test-error.txt'}
New-Item -ItemType Directory release -Force | Out-Null
$setup="release/VODKA-Mod-Updater-Setup.exe"
& $cc @flags @resources "/out:$setup" Setup.cs
if($LASTEXITCODE){throw 'Installer build failed'}
$zip='release/VODKA-Mod-Updater-portable-win-x64.zip'
Compress-Archive -LiteralPath @($items | ForEach-Object {"dist/$_"}) -DestinationPath $zip -Force
$hashes=Get-FileHash $setup,$zip | ForEach-Object {"$($_.Hash)  $(Split-Path $_.Path -Leaf)"}
$notes=(Get-Content INSTALL.md -Raw -Encoding UTF8)+"`n## SHA-256`n`n"+(($hashes | ForEach-Object {"    $_"}) -join "`n")
$notes | Set-Content release/RELEASE.md -Encoding UTF8
$hashes
