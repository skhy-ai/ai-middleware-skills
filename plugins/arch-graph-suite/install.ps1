param(
    [switch]$AllIDEs
)

$ErrorActionPreference = "Stop"
$BundleRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
$PluginDest = "$HOME\.gemini\config\plugins\arch-graph-suite"

# 1. Install full self-sustained Antigravity plugin (single source for Antigravity, no duplicates in ~/.agents/skills)
if (Test-Path $PluginDest) { Remove-Item -Recurse -Force $PluginDest }
New-Item -ItemType Directory -Force -Path $PluginDest | Out-Null
foreach ($item in @("plugin.json", "README.md", "rules", "skills")) {
    $src = Join-Path $BundleRoot $item
    if (Test-Path $src) {
        Copy-Item -Recurse -Force $src (Join-Path $PluginDest $item)
    }
}
Write-Host "[OK] Installed self-sustained Antigravity plugin to $PluginDest"

# 2. Optional: sync bundled skills to other agent CLIs / IDEs only when -AllIDEs is passed
if ($AllIDEs) {
    $BundledSkills = Get-ChildItem (Join-Path $BundleRoot "skills") -Directory
    $SkillRoots = @(
        "$HOME\.agents\skills",
        "$HOME\.claude\skills",
        "$HOME\.codeium\windsurf\skills",
        "$HOME\.cursor\skills"
    )
    foreach ($root in $SkillRoots) {
        New-Item -ItemType Directory -Force -Path $root | Out-Null
        foreach ($skill in $BundledSkills) {
            $dst = Join-Path $root $skill.Name
            if (Test-Path $dst) { Remove-Item -Recurse -Force $dst }
            Copy-Item -Recurse -Force $skill.FullName $dst
        }
        Write-Host "[OK] Synced $($BundledSkills.Count) bundled skills to $root"
    }
}
