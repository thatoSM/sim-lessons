#Requires -Version 5.1
<#
.SYNOPSIS
  Lesson 0 (Windows side): checks your PC, then installs WSL with Ubuntu 24.04.
.DESCRIPTION
  Safe to re-run. Run it in an ADMINISTRATOR PowerShell window.
#>

$ErrorActionPreference = 'Stop'
$MinFreeGB = 30
$Distro = 'Ubuntu-24.04'

# --- Step 1: free space on C: ---
Write-Host '[1/3] Checking free space on C: ...'
$drive = Get-PSDrive -Name C
$freeGB = [math]::Round($drive.Free / 1GB, 1)
Write-Host "      Free space on C: $freeGB GB"
if ($freeGB -lt $MinFreeGB) {
    Write-Warning "You need about $MinFreeGB GB free (ROS 2 + Gazebo are big). Free up space and run this again."
    exit 1
}

# --- Step 2: admin rights ---
Write-Host '[2/3] Checking administrator rights ...'
$principal = New-Object Security.Principal.WindowsPrincipal([Security.Principal.WindowsIdentity]::GetCurrent())
if (-not $principal.IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)) {
    Write-Warning 'Not running as Administrator. Right-click PowerShell > Run as administrator, then run this script again.'
    exit 1
}

# --- Step 3: install WSL + Ubuntu ---
Write-Host "[3/3] Installing WSL with $Distro ..."
# --list --quiet prints UTF-16, so strip null characters before comparing
# WHY: when WSL is not installed yet, wsl.exe writes an error to stderr. On
# Windows PowerShell 5.1 with ErrorActionPreference = Stop that error ends the
# script before the install runs, so the check is allowed to fail quietly here.
$installed = @()
try {
    $ErrorActionPreference = 'Continue'
    $installed = (wsl.exe --list --quiet 2>$null) -replace "`0", ''
}
catch {
    $installed = @()
}
finally {
    $ErrorActionPreference = 'Stop'
}
if ($installed -contains $Distro) {
    Write-Host "      $Distro is already installed. Nothing to do."
}
else {
    wsl.exe --install -d $Distro
    # WHY: a fresh WSL install usually needs a reboot before Ubuntu can start
    Write-Host ''
    Write-Host 'Done. If Windows asks you to restart, RESTART NOW.' -ForegroundColor Yellow
    Write-Host "After the restart, open 'Ubuntu 24.04' from the Start menu to create your username and password."
}
Write-Host 'Next: follow LESSON_0.md, Part 3.'
