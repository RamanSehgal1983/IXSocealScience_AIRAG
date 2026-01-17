# PowerShell script to create a desktop shortcut for Agentic RAG

# Get paths
$DesktopPath = [Environment]::GetFolderPath("Desktop")
$ProjectPath = Split-Path -Parent $MyInvocation.MyCommand.Path
$BatchFile = Join-Path $ProjectPath "launch_app.bat"
$ShortcutPath = Join-Path $DesktopPath "Agentic RAG.lnk"

# Check if batch file exists
if (-not (Test-Path $BatchFile)) {
    Write-Host "Error: launch_app.bat not found at $BatchFile" -ForegroundColor Red
    Write-Host "Please run this script from the project directory" -ForegroundColor Yellow
    exit 1
}

# Create WScript Shell object
$WScriptShell = New-Object -ComObject WScript.Shell
$Shortcut = $WScriptShell.CreateShortcut($ShortcutPath)

# Set shortcut properties
$Shortcut.TargetPath = $BatchFile
$Shortcut.WorkingDirectory = $ProjectPath
$Shortcut.Description = "Launch Agentic RAG Social Science Tutor"
$Shortcut.IconLocation = "$env:SystemRoot\System32\SHELL32.dll,15" # Book icon
$Shortcut.Save()

Write-Host "Desktop shortcut created successfully!" -ForegroundColor Green
Write-Host "Location: $ShortcutPath" -ForegroundColor Cyan
Write-Host ""
Write-Host "The shortcut has been created with:" -ForegroundColor Yellow
Write-Host "  Target: $BatchFile" -ForegroundColor Gray
Write-Host "  Working directory: $ProjectPath" -ForegroundColor Gray
Write-Host "  Icon: Book/Education icon" -ForegroundColor Gray
Write-Host ""
Write-Host "Double-click 'Agentic RAG' on your desktop to launch the application." -ForegroundColor Green
