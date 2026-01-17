# PowerShell script to launch the Agentic RAG application
# This script activates the virtual environment and starts the Streamlit app

param(
    [switch]$Help
)

if ($Help) {
    Write-Host "Agentic RAG Launcher"
    Write-Host "Usage: .\launch_app_simple.ps1 [-Help]"
    Write-Host ""
    Write-Host "This script launches the Agentic RAG Streamlit application."
    exit 0
}

# Get the script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path

Write-Host "Agentic RAG Launcher" -ForegroundColor Green
Write-Host "=====================" -ForegroundColor Green
Write-Host ""

# Check if we're in the correct directory
if (-not (Test-Path "$ScriptDir\app.py")) {
    Write-Host "Error: app.py not found" -ForegroundColor Red
    Write-Host "Please ensure this script is in the same directory as app.py" -ForegroundColor Yellow
    exit 1
}

# Check for virtual environment
$VenvPath = "$ScriptDir\venv"
if (-not (Test-Path $VenvPath)) {
    Write-Host "Error: Virtual environment not found at $VenvPath" -ForegroundColor Red
    Write-Host "Please create a virtual environment or install dependencies globally" -ForegroundColor Yellow
    exit 1
}

# Check for .env file
if (Test-Path "$ScriptDir\.env") {
    Write-Host "Found .env file" -ForegroundColor Green
} else {
    Write-Host "Warning: .env file not found" -ForegroundColor Yellow
    Write-Host "Make sure GROQ_API_KEY is set" -ForegroundColor Yellow
}

Write-Host ""
Write-Host "Starting Agentic RAG application..." -ForegroundColor Cyan
Write-Host "Project directory: $ScriptDir" -ForegroundColor DarkGray
Write-Host "Web interface: http://localhost:8501" -ForegroundColor DarkGray
Write-Host ""

# Activate virtual environment and run Streamlit
Write-Host "Activating virtual environment..." -ForegroundColor DarkGray

# Build the command to activate venv and run streamlit
$PythonExe = "$VenvPath\Scripts\python.exe"
$StreamlitExe = "$VenvPath\Scripts\streamlit.exe"

if (-not (Test-Path $PythonExe)) {
    Write-Host "Error: Python not found in virtual environment" -ForegroundColor Red
    Write-Host "Please check your virtual environment setup" -ForegroundColor Yellow
    exit 1
}

if (-not (Test-Path $StreamlitExe)) {
    Write-Host "Error: Streamlit not found in virtual environment" -ForegroundColor Red
    Write-Host "Installing Streamlit in virtual environment..." -ForegroundColor Yellow
    & $PythonExe -m pip install streamlit
    if ($LASTEXITCODE -ne 0) {
        Write-Host "Failed to install Streamlit" -ForegroundColor Red
        exit 1
    }
}

Write-Host "Press Ctrl+C to stop the application" -ForegroundColor Yellow
Write-Host ""

# Change to project directory and run Streamlit using venv Python
Set-Location $ScriptDir
& $StreamlitExe run app.py
