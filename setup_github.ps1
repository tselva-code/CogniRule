# Quick GitHub Setup Script for Windows
# Run this after creating the repository on GitHub

Write-Host "========================================" -ForegroundColor Blue
Write-Host "CogniRule GitHub Repository Setup" -ForegroundColor Blue
Write-Host "========================================" -ForegroundColor Blue

# Check if we're in the right directory
if (-not (Test-Path "README.md")) {
    Write-Host "Error: Please run this from the CogniRule directory" -ForegroundColor Red
    exit 1
}

# Check git status
Write-Host "`n✓ Checking Git status..." -ForegroundColor Green
git status

# Add remote
Write-Host "`n► Adding GitHub remote..." -ForegroundColor Green
git remote add origin https://github.com/tselva-code/CogniRule.git

# Rename branch to main
Write-Host "`n► Renaming branch to main..." -ForegroundColor Green
git branch -M main

# Push to GitHub
Write-Host "`n► Pushing to GitHub..." -ForegroundColor Green
git push -u origin main

Write-Host "`n========================================" -ForegroundColor Blue
Write-Host "✓ Repository successfully pushed!" -ForegroundColor Green
Write-Host "========================================" -ForegroundColor Blue
Write-Host "`nView your repository at:" -ForegroundColor White
Write-Host "https://github.com/tselva-code/CogniRule" -ForegroundColor Blue
