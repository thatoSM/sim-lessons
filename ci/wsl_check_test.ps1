# Proves the WSL "already installed?" check in lesson-0/setup.ps1 survives wsl.exe writing to stderr.
# Runs in Windows PowerShell 5.1 (the bug) and pwsh. A function named wsl.exe stands in for the real one.
$ErrorActionPreference = 'Stop'
$setup = Join-Path $PSScriptRoot '..\lesson-0\setup.ps1'
$ast = [System.Management.Automation.Language.Parser]::ParseFile($setup, [ref]$null, [ref]$null)

# Find the try/catch that assigns $installed (the code under test), not a copy of it
$try = $ast.Find({ param($n) $n -is [System.Management.Automation.Language.TryStatementAst] -and $n.Extent.Text -match '\$installed' }, $true)
if (-not $try) { throw 'No try/catch around the $installed check in setup.ps1' }

# The pre-fix version of the same line, to show this fake really reproduces the crash on 5.1
$oldLine = '$installed = (wsl.exe --list --quiet 2>$null) -replace "`0", ""'

function wsl.exe {
    # a real native process: writes to stderr and exits 1, like wsl.exe when WSL is not installed
    cmd.exe /c 'echo WSL is not installed 1>&2 & exit /b 1'
}

$Distro = 'Ubuntu-24.04'

# 1. old code: must throw on 5.1, otherwise this test proves nothing
$crashed = $false
try { Invoke-Expression $oldLine } catch { $crashed = $true }
if ($PSVersionTable.PSVersion.Major -le 5 -and -not $crashed) { throw 'Fake wsl.exe did not reproduce the 5.1 crash, so the test is not valid' }
Write-Host "Old code crashed: $crashed (expected True on 5.1)"

# 2. new code: must not throw and must fall through to the install branch
$installed = 'stale'
Invoke-Expression $try.Extent.Text
if ($installed -contains $Distro) { throw 'Check wrongly says the distro is installed' }
Write-Host 'OK: not-installed case falls through to wsl --install'
# the fake wsl.exe left $LASTEXITCODE = 1, which the CI shell would report as a failure
exit 0
