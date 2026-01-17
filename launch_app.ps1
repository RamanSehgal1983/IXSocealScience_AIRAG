# PowerShell script to launch the Agentic RAG application
# This script sets up the environment and starts the Streamlit app

param(
    [switch]$Help,
    [switch]$NoBrowser,
    [string]$Port = "8501"
)

if ($Help) {
    Write-Host "Agentic RAG Launcher"
    Write-Host "Usage: .\launch_app.ps1 [-Help] [-NoBrowser] [-Port <port_number>]"
    Write-Host ""
    Write-Host "Options:"
    Write-Host "  -Help       Show this help message"
    Write-Host "  -NoBrowser  Don't open browser automatically"
    Write-Host "  -Port       Specify port (default: 8501)"
    exit 0
}

# Get the script directory
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
Write-Host "Agentic RAG Launcher" -ForegroundColor Green
Write-Host "=====================" -ForegroundColor Green
Write-Host ""

# Check if we're in the correct directory
if (-not (Test-Path "$ScriptDir\app.py")) {
    Write-Host "Error: app.py not found in $ScriptDir" -ForegroundColor Red
    Write-Host "Please ensure this script is in the same directory as app.py" -ForegroundColor Yellow
    exit 1
}

# Check for .env file
if (Test-Path "$ScriptDir\.env") {
    Write-Host "✓ Found .env file" -ForegroundColor Green
    
    # Load environment variables from .env file
    Get-Content "$ScriptDir\.env" | ForEach-Object {
        if ($_ -match '^\s*([^#][^=]+)=(.*)') {
            $key = $matches[1].Trim()
            $value = $matches[2].Trim()
            [Environment]::SetEnvironmentVariable($key, $value, "Process")
            Write-Host "  Loaded: $key" -ForegroundColor DarkGray
        }
    }
} else {
    Write-Host "⚠ Warning: .env file not found" -ForegroundColor Yellow
    Write-Host "  Make sure GROQ_API_KEY is set in system environment variables" -ForegroundColor Yellow
}

# Check for GROQ_API_KEY
$GroqKey = [Environment]::GetEnvironmentVariable("GROQ_API_KEY", "Process")
if ([string]::IsNullOrEmpty($GroqKey)) {
    Write-Host "❌ Error: GROQ_API_KEY not found in environment" -ForegroundColor Red
    Write-Host "  Please set it in your .env file or system environment variables" -ForegroundColor Yellow
    exit 1
} else {
    Write-Host "✓ GROQ_API_KEY is configured" -ForegroundColor Green
}

# Check Python installation
try {
    $PythonVersion = python --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Python not found"
    }
    Write-Host "✓ $PythonVersion" -ForegroundColor Green
} catch {
    Write-Host "❌ Error: Python not found or not in PATH" -ForegroundColor Red
    Write-Host "  Please install Python 3.13 or later" -ForegroundColor Yellow
    exit 1
}

# Check Streamlit installation
try {
    $StreamlitVersion = streamlit --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        throw "Streamlit not found"
    }
    Write-Host "✓ Streamlit installed" -ForegroundColor Green
} catch {
    Write-Host "❌ Error: Streamlit not found" -ForegroundColor Red
    Write-Host "  Installing Streamlit via pip..." -ForegroundColor Yellow
    pip install streamlit
    if ($LASTEXITCODE -ne 0) {
        Write-Host "  Failed to install Streamlit" -ForegroundColor Red
        exit 1
    }
    Write-Host "✓ Streamlit installed successfully" -ForegroundColor Green
}

# Build Streamlit command
$StreamlitArgs = @("run", "app.py")
if ($NoBrowser) {
    $StreamlitArgs += "--server.headless"
    $StreamlitArgs += "true"
}
$StreamlitArgs += "--server.port"
$StreamlitArgs += $Port

Write-Host ""
Write-Host "Starting Agentic RAG application..." -ForegroundColor Cyan
Write-Host "Project directory: $ScriptDir" -ForegroundColor DarkGray
Write-Host "Web interface: http://localhost:$Port" -ForegroundColor DarkGray
Write-Host ""
Write-Host "Press Ctrl+C to stop the application" -ForegroundColor Yellow
Write-Host ""

# Change to project directory and run Streamlit
Set-Location $ScriptDir
streamlit @StreamlitArgs
