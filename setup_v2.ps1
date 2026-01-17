# Setup script for Version 2 development environment

Write-Host "Setting up Version 2 development environment..." -ForegroundColor Cyan
Write-Host ""

# Step 1: Initialize git repository
Write-Host "Step 1: Initializing git repository..." -ForegroundColor Yellow
git init
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Git repository initialized" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to initialize git" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 2: Add all files
Write-Host "Step 2: Adding files to git..." -ForegroundColor Yellow
git add .
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Files added to git" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to add files" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 3: Initial commit
Write-Host "Step 3: Creating initial commit..." -ForegroundColor Yellow
git commit -m "Version 2.0: Initial copy from Version 1.0"
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Initial commit created" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to create commit" -ForegroundColor Red
    exit 1
}

Write-Host ""

# Step 4: Create version2 branch
Write-Host "Step 4: Creating version2 branch..." -ForegroundColor Yellow
git checkout -b version2
if ($LASTEXITCODE -eq 0) {
    Write-Host "✓ Created and switched to version2 branch" -ForegroundColor Green
} else {
    Write-Host "✗ Failed to create version2 branch" -ForegroundColor Red
    exit 1
}

Write-Host ""
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host "VERSION 2 SETUP COMPLETE!" -ForegroundColor Green
Write-Host "=" * 60 -ForegroundColor Cyan
Write-Host ""
Write-Host "Your Version 2 development environment is ready!" -ForegroundColor White
Write-Host ""
Write-Host "Next steps:" -ForegroundColor Yellow
Write-Host "1. Create virtual environment: python -m venv venv" -ForegroundColor White
Write-Host "2. Activate venv: venv\Scripts\activate" -ForegroundColor White
Write-Host "3. Install dependencies: pip install -r requirements.txt" -ForegroundColor White
Write-Host "4. Create desktop shortcut: Run create_desktop_shortcut.ps1 as Administrator" -ForegroundColor White
Write-Host ""
Write-Host "To start development:" -ForegroundColor Yellow
Write-Host "- Make your changes in this directory" -ForegroundColor White
Write-Host "- Use git to commit changes" -ForegroundColor White
Write-Host "- Desktop shortcut for v2 will be separate from v1" -ForegroundColor White
