# Create Desktop Shortcut for Agentic RAG Version 2
# Run this script as Administrator

# Configuration
$projectPath = "C:\Users\raman\OneDrive\Documents\Tanishi School\Class IX\4. AgenticRAG-v2"
$shortcutName = "Agentic RAG v2"
$iconPath = "C:\Windows\System32\SHELL32.dll"
$iconIndex = 71  # Folder with document icon

# Create shortcut on Desktop
$desktopPath = [Environment]::GetFolderPath("Desktop")
$shortcutPath = Join-Path $desktopPath "$shortcutName.lnk"

# PowerShell command to launch the app
$powershellCommand = @"
cd `"$projectPath`"
if (Test-Path `"venv\Scripts\activate`") {
    & `"venv\Scripts\activate`"
    streamlit run app.py
} else {
    Write-Host `"Virtual environment not found. Creating one...`" -ForegroundColor Yellow
    python -m venv venv
    & `"venv\Scripts\activate`"
    pip install -r requirements.txt
    streamlit run app.py
}
"@

# Encode the command to avoid issues with special characters
$encodedCommand = [Convert]::ToBase64String([Text.Encoding]::Unicode.GetBytes($powershellCommand))

# Create the shortcut
$WshShell = New-Object -ComObject WScript.Shell
$shortcut = $WshShell.CreateShortcut($shortcutPath)
$shortcut.TargetPath = "C:\Windows\System32\WindowsPowerShell\v1.0\powershell.exe"
$shortcut.Arguments = "-NoExit -ExecutionPolicy Bypass -EncodedCommand $encodedCommand"
$shortcut.WorkingDirectory = $projectPath
$shortcut.Description = "Agentic RAG Version 2 - AI Social Science Tutor"
$shortcut.IconLocation = "$iconPath,$iconIndex"
$shortcut.Save()

Write-Host "Desktop shortcut created for Version 2: $shortcutName" -ForegroundColor Green
Write-Host "Location: $shortcutPath" -ForegroundColor Cyan
Write-Host ""
Write-Host "IMPORTANT: Version 2 is separate from Version 1" -ForegroundColor Yellow
Write-Host "- Version 1 shortcut: 'Agentic RAG' (points to 3. AgenticRAG)" -ForegroundColor White
Write-Host "- Version 2 shortcut: 'Agentic RAG v2' (points to 4. AgenticRAG-v2)" -ForegroundColor White
Write-Host ""
Write-Host "Double-click 'Agentic RAG v2' on your desktop to start Version 2" -ForegroundColor Green
