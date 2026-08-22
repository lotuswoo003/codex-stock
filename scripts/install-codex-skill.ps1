param(
    [switch]$Force
)

$ErrorActionPreference = "Stop"
$repoRoot = Split-Path -Parent $PSScriptRoot
$source = Join-Path $repoRoot "skills\analyze-a-share-stocks"
$codexHome = if ($env:CODEX_HOME) { $env:CODEX_HOME } else { Join-Path $HOME ".codex" }
$skillsHome = Join-Path $codexHome "skills"
$destination = Join-Path $skillsHome "analyze-a-share-stocks"
$resolvedSkillsHome = [System.IO.Path]::GetFullPath($skillsHome).TrimEnd('\', '/')
$resolvedDestination = [System.IO.Path]::GetFullPath($destination)
$expectedPrefix = $resolvedSkillsHome + [System.IO.Path]::DirectorySeparatorChar

if (-not $resolvedDestination.StartsWith($expectedPrefix, [System.StringComparison]::OrdinalIgnoreCase)) {
    throw "Refusing to install outside the Codex skills directory: $resolvedDestination"
}

if (-not (Test-Path -LiteralPath $source)) {
    throw "Repository skill not found: $source"
}
if ((Test-Path -LiteralPath $destination) -and -not $Force) {
    throw "Skill already exists at $destination. Re-run with -Force to replace it."
}

New-Item -ItemType Directory -Path $skillsHome -Force | Out-Null
if (Test-Path -LiteralPath $destination) {
    Remove-Item -LiteralPath $destination -Recurse -Force
}
Copy-Item -LiteralPath $source -Destination $destination -Recurse

Write-Host "Installed analyze-a-share-stocks to $destination"
Write-Host "Restart Codex or open a new task so the skill list is refreshed."
