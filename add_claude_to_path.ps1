# Adds %USERPROFILE%\.local\bin to the end of your own PATH, once. The old PATH is saved next to this file first.
$ErrorActionPreference = 'Stop'
$folder = Join-Path $env:USERPROFILE '.local\bin'
if (-not (Test-Path $folder)) { Write-Host "This folder was not found, so nothing was changed: $folder"; exit }
$key = [Microsoft.Win32.Registry]::CurrentUser.OpenSubKey('Environment', $true)
$old = [string]$key.GetValue('Path', '', [Microsoft.Win32.RegistryValueOptions]::DoNotExpandEnvironmentNames)
$have = $old -split ';' | ForEach-Object { [Environment]::ExpandEnvironmentVariables($_).TrimEnd('\') }
if ($have -contains $folder) { Write-Host 'It was already there. Nothing was changed.'; exit }
Set-Content -Path (Join-Path $PSScriptRoot 'old_path_backup.txt') -Value $old
$new = if ($old) { $old.TrimEnd(';') + ';' + $folder } else { $folder }
$key.SetValue('Path', $new, [Microsoft.Win32.RegistryValueKind]::ExpandString)
$key.Close()
[Environment]::SetEnvironmentVariable('CLAUDE_PATH_REFRESH', $null, 'User')   # tells Windows that the settings changed
Write-Host 'Done. Close VS Code and every terminal, then open them again.'
