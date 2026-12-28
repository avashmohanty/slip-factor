# Publish this folder as https://github.com/avashmohanty/slip-factor
# Uses the GitHub CLI (gh) when it is installed and signed in; otherwise falls
# back to plain git. No tokens are stored in this script.
# Run from PowerShell:  powershell -ExecutionPolicy Bypass -File .\push_to_github.ps1
# Native git/gh calls report through $LASTEXITCODE; keep going and check it.
$ErrorActionPreference = "Continue"

$Owner       = "avashmohanty"
$RepoName    = "slip-factor"
$Description = "Learn each team's real slip from its own delivery history and re-forecast open commitments with honest P50/P80 dates. Python stdlib, CSV/JSON in, Markdown/CSV/HTML out."
$Topics      = @("program-management", "project-management", "pmo", "forecasting", "estimation", "delivery-management", "python", "csv", "open-source")
$Url         = "https://github.com/$Owner/$RepoName"

Set-Location -Path $PSScriptRoot

if (-not (Get-Command git -ErrorAction SilentlyContinue)) {
    Write-Host "git is required: https://git-scm.com/downloads"; exit 1
}
$email = git config user.email
if (-not $email) {
    Write-Host "Set your git identity first, for example:"
    Write-Host '  git config --global user.name  "Your Name"'
    Write-Host '  git config --global user.email "you@example.com"'
    exit 1
}

if (-not (Test-Path .git)) { git init -q }
git checkout -q -B main 2>$null
if ($LASTEXITCODE -ne 0) { git symbolic-ref HEAD refs/heads/main }
git add -A
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) {
    git commit -q -m "Release $RepoName 1.0.0"
    Write-Host "Committed."
} else {
    Write-Host "Nothing new to commit."
}

function Test-Remote { git remote get-url origin 2>$null | Out-Null; return ($LASTEXITCODE -eq 0) }

$haveGh = $false
if (Get-Command gh -ErrorAction SilentlyContinue) {
    gh auth status 2>$null | Out-Null
    if ($LASTEXITCODE -eq 0) { $haveGh = $true }
}

if ($haveGh) {
    gh repo view "$Owner/$RepoName" 2>$null | Out-Null
    if ($LASTEXITCODE -ne 0) {
        gh repo create "$Owner/$RepoName" --public --description "$Description"
    }
    if (-not (Test-Remote)) { git remote add origin "$Url.git" }
    git push -u origin main
    if ($LASTEXITCODE -ne 0) { Write-Host "Push failed."; exit 1 }
    $topicArgs = @()
    foreach ($t in $Topics) { $topicArgs += @("--add-topic", $t) }
    gh repo edit "$Owner/$RepoName" --description "$Description" @topicArgs
} else {
    Write-Host "GitHub CLI not found or not signed in, using plain git."
    Write-Host "If the repo does not exist yet, create an empty public repo named $RepoName at https://github.com/new"
    if (-not (Test-Remote)) { git remote add origin "$Url.git" }
    git push -u origin main
    if ($LASTEXITCODE -ne 0) { Write-Host "Push failed. Check the repo exists and you are signed in to GitHub."; exit 1 }
    Write-Host "Add the description and topics in the repo's About panel:"
    Write-Host "  Description: $Description"
    Write-Host ("  Topics: " + ($Topics -join ", "))
}

Write-Host ""
Write-Host "Done: $Url"
